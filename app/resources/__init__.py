from app.api.auth import auth_bp
from app.api.predict import predict_bp
from app.api.admin import admin_bp
from app.api.user_history import user_history_bp


def register_blueprints(app):
    """Register all API blueprints."""
    app.register_blueprint(auth_bp)
    app.register_blueprint(predict_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(user_history_bp)