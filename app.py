from flask import Flask, render_template, redirect, url_for, request, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, date
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'leave-mgmt-secret-2024'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///leave.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'


# ── Models ──────────────────────────────────────────────
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), default='employee')  # 'admin' or 'employee'
    department = db.Column(db.String(50), default='Engineering')
    leaves = db.relationship('LeaveRequest', backref='employee', lazy=True,
                             foreign_keys='LeaveRequest.user_id')

    def set_password(self, pw): self.password_hash = generate_password_hash(pw)
    def check_password(self, pw): return check_password_hash(self.password_hash, pw)


class LeaveRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    leave_type = db.Column(db.String(30), nullable=False)  # sick, casual, earned, unpaid
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    reason = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, approved, rejected
    applied_on = db.Column(db.DateTime, default=datetime.utcnow)
    reviewed_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    review_comment = db.Column(db.Text, default='')
    reviewed_on = db.Column(db.DateTime, nullable=True)
    reviewer = db.relationship('User', foreign_keys=[reviewed_by])

    @property
    def days(self):
        return (self.end_date - self.start_date).days + 1


@login_manager.user_loader
def load_user(uid): return User.query.get(int(uid))


# ── Auth ─────────────────────────────────────────────────
@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        user = User.query.filter_by(email=request.form['email']).first()
        if user and user.check_password(request.form['password']):
            login_user(user)
            return redirect(url_for('dashboard'))
        flash('Invalid email or password', 'error')
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))


# ── Dashboard ─────────────────────────────────────────────
@app.route('/dashboard')
@login_required
def dashboard():
    if current_user.role == 'admin':
        pending = LeaveRequest.query.filter_by(status='pending').count()
        total = LeaveRequest.query.count()
        approved = LeaveRequest.query.filter_by(status='approved').count()
        rejected = LeaveRequest.query.filter_by(status='rejected').count()
        recent = LeaveRequest.query.order_by(LeaveRequest.applied_on.desc()).limit(8).all()
        employees = User.query.filter_by(role='employee').count()
        return render_template('admin_dashboard.html',
                               pending=pending, total=total,
                               approved=approved, rejected=rejected,
                               recent=recent, employees=employees)
    else:
        my_leaves = LeaveRequest.query.filter_by(user_id=current_user.id)\
                        .order_by(LeaveRequest.applied_on.desc()).all()
        pending = sum(1 for l in my_leaves if l.status == 'pending')
        approved = sum(1 for l in my_leaves if l.status == 'approved')
        used_days = sum(l.days for l in my_leaves if l.status == 'approved')
        return render_template('employee_dashboard.html',
                               leaves=my_leaves, pending=pending,
                               approved=approved, used_days=used_days)


# ── Apply Leave ───────────────────────────────────────────
@app.route('/apply', methods=['GET', 'POST'])
@login_required
def apply_leave():
    if request.method == 'POST':
        start = datetime.strptime(request.form['start_date'], '%Y-%m-%d').date()
        end = datetime.strptime(request.form['end_date'], '%Y-%m-%d').date()
        if end < start:
            flash('End date cannot be before start date', 'error')
            return redirect(url_for('apply_leave'))
        leave = LeaveRequest(
            user_id=current_user.id,
            leave_type=request.form['leave_type'],
            start_date=start,
            end_date=end,
            reason=request.form['reason']
        )
        db.session.add(leave)
        db.session.commit()
        flash('Leave request submitted successfully!', 'success')
        return redirect(url_for('dashboard'))
    return render_template('apply_leave.html')


# ── Admin: All Requests ───────────────────────────────────
@app.route('/admin/requests')
@login_required
def admin_requests():
    if current_user.role != 'admin':
        return redirect(url_for('dashboard'))
    status_filter = request.args.get('status', 'all')
    q = LeaveRequest.query
    if status_filter != 'all':
        q = q.filter_by(status=status_filter)
    leaves = q.order_by(LeaveRequest.applied_on.desc()).all()
    return render_template('admin_requests.html', leaves=leaves, status_filter=status_filter)


# ── Admin: Approve / Reject ───────────────────────────────
@app.route('/admin/review/<int:leave_id>', methods=['POST'])
@login_required
def review_leave(leave_id):
    if current_user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    leave = LeaveRequest.query.get_or_404(leave_id)
    action = request.form.get('action')
    comment = request.form.get('comment', '')
    if action in ('approved', 'rejected'):
        leave.status = action
        leave.reviewed_by = current_user.id
        leave.review_comment = comment
        leave.reviewed_on = datetime.utcnow()
        db.session.commit()
        flash(f'Leave request {action}.', 'success')
    return redirect(url_for('admin_requests'))


# ── Admin: Employees ──────────────────────────────────────
@app.route('/admin/employees')
@login_required
def admin_employees():
    if current_user.role != 'admin':
        return redirect(url_for('dashboard'))
    employees = User.query.filter_by(role='employee').all()
    return render_template('admin_employees.html', employees=employees)


# ── API: Leave Stats (JSON) ───────────────────────────────
@app.route('/api/stats')
@login_required
def api_stats():
    if current_user.role == 'admin':
        data = {
            'pending': LeaveRequest.query.filter_by(status='pending').count(),
            'approved': LeaveRequest.query.filter_by(status='approved').count(),
            'rejected': LeaveRequest.query.filter_by(status='rejected').count(),
        }
    else:
        leaves = LeaveRequest.query.filter_by(user_id=current_user.id).all()
        data = {
            'pending': sum(1 for l in leaves if l.status == 'pending'),
            'approved': sum(1 for l in leaves if l.status == 'approved'),
            'rejected': sum(1 for l in leaves if l.status == 'rejected'),
        }
    return jsonify(data)


# ── Seed Data ─────────────────────────────────────────────
def seed():
    with app.app_context():
        db.create_all()
        if User.query.first():
            return
        admin = User(name='Admin User', email='admin@company.com',
                     role='admin', department='HR')
        admin.set_password('admin123')
        db.session.add(admin)

        employees = [
            ('Priya Sharma', 'priya@company.com', 'Engineering'),
            ('Rahul Mehta', 'rahul@company.com', 'Engineering'),
            ('Ananya Patel', 'ananya@company.com', 'Design'),
        ]
        for name, email, dept in employees:
            u = User(name=name, email=email, department=dept)
            u.set_password('emp123')
            db.session.add(u)
        db.session.flush()

        priya = User.query.filter_by(email='priya@company.com').first()
        rahul = User.query.filter_by(email='rahul@company.com').first()

        sample_leaves = [
            LeaveRequest(user_id=priya.id, leave_type='sick',
                         start_date=date(2025, 5, 10), end_date=date(2025, 5, 11),
                         reason='Fever and cold', status='approved',
                         reviewed_by=admin.id, review_comment='Take care!',
                         reviewed_on=datetime(2025, 5, 9)),
            LeaveRequest(user_id=rahul.id, leave_type='casual',
                         start_date=date(2025, 5, 20), end_date=date(2025, 5, 20),
                         reason='Personal work', status='pending'),
            LeaveRequest(user_id=priya.id, leave_type='earned',
                         start_date=date(2025, 6, 1), end_date=date(2025, 6, 5),
                         reason='Family vacation', status='pending'),
        ]
        for l in sample_leaves:
            db.session.add(l)
        db.session.commit()
        print("✅ Seed data created.")


from context import register_context
register_context(app)

if __name__ == '__main__':
    seed()
    app.run(debug=True, port=5000)
