from flask import Flask
from flask_cors import CORS
from .config import Config
from .extensions import db, jwt, bcrypt, limiter
from .resources import register_blueprints

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # ✅ ADD CORS HERE
    CORS(app, resources={
        r"/api/*": {
            "origins": ["http://localhost:3000", "http://localhost:3009", "http://localhost:5173"],
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization", "Accept"],
            "supports_credentials": True,
            "max_age": 3600
        }
    })
    
    # Initialize extensions
    db.init_app(app)
    jwt.init_app(app)
    bcrypt.init_app(app)
    limiter.init_app(app)

    # Register blueprints
    register_blueprints(app)

    # Health check route
    @app.route('/')
    def index():
        try:
            # Test MongoDB connection
            db.cx.server_info()  # if connected, no exception
            mongo_status = "Connected ✅"
        except Exception as e:
            mongo_status = f"Connection Failed ❌ - {str(e)}"

        return {
            "message": "Ecom Price Genius Backend Running ✅",
            "mongo_status": mongo_status
        }

    return app
