# LeaveFlow – Employee Leave Management System

A clean, production-ready Flask application for managing employee leave requests with role-based access.

## Features

- **Role-based access**: Admin and Employee roles with separate dashboards
- **Leave types**: Sick, Casual, Earned/Privilege, Unpaid
- **Admin actions**: Approve or reject requests with comments
- **Real-time stats**: Dashboard with leave counts and summaries
- **REST API**: `/api/stats` endpoint returns JSON stats
- **Clean UI**: Modern, responsive design with DM Sans typography

## Tech Stack

- **Backend**: Python 3 · Flask · Flask-SQLAlchemy · Flask-Login
- **Database**: SQLite (easily swappable to PostgreSQL)
- **Auth**: Werkzeug password hashing · JWT-ready
- **Frontend**: Jinja2 templates · Vanilla CSS · No heavy frameworks

## Project Structure

```
leave-management/
├── app.py              # Main Flask app: models, routes, auth
├── context.py          # Template context processors
├── templates/
│   ├── base.html       # Sidebar layout, nav, alerts
│   ├── login.html      # Auth page with demo credential fill
│   ├── admin_dashboard.html
│   ├── admin_requests.html
│   ├── admin_employees.html
│   └── employee_dashboard.html
│   └── apply_leave.html
└── instance/
    └── leave.db        # SQLite DB (auto-created)
```

## Setup & Run

```bash
# 1. Create virtual environment
python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install flask flask-sqlalchemy flask-login werkzeug

# 3. Run the app (seeds demo data automatically)
python app.py
```

Open http://localhost:5000

## Demo Credentials

| Role     | Email                  | Password  |
|----------|------------------------|-----------|
| Admin    | admin@company.com      | admin123  |
| Employee | priya@company.com      | emp123    |
| Employee | rahul@company.com      | emp123    |
| Employee | ananya@company.com     | emp123    |

## API Endpoint

```
GET /api/stats    → JSON with pending/approved/rejected counts
```

## Extending This Project (Interview Talking Points)

- **Swap SQLite → PostgreSQL**: change `SQLALCHEMY_DATABASE_URI` to a Postgres URL
- **Add JWT tokens**: replace Flask-Login sessions with `flask-jwt-extended` for a pure REST API
- **Add PySpark**: export leave data to a data lake and analyze usage patterns by department
- **Email notifications**: use `smtplib` or `flask-mail` to notify employees on status change
- **Docker**: add a `Dockerfile` + `docker-compose.yml` to containerize the app
- **Tests**: write unit tests with `pytest` + `pytest-flask` for each route

## Skills Demonstrated (matches JD)

- Python · Flask · SQLAlchemy ORM
- Role-based access control (RBAC)
- Clean, maintainable code structure
- REST API design (`/api/stats`)
- Git-friendly project layout
- Agile-ready (each feature is an isolated module)
