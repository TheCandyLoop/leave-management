from datetime import datetime

def register_context(app):
    @app.context_processor
    def inject_now():
        return {'now': datetime.utcnow()}
