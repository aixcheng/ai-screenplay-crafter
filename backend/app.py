"""Flask 应用工厂"""
from flask import Flask
from flask_cors import CORS
from backend.config import Config
from backend.models.task import init_db
from backend.api.routes import api_bp
from backend.api.auth_routes import auth_bp
from backend.api.project_routes import project_bp


def create_app() -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    with app.app_context():
        init_db()

    app.register_blueprint(api_bp, url_prefix="/api")
    app.register_blueprint(auth_bp, url_prefix="/api")
    app.register_blueprint(project_bp, url_prefix="/api")
    return app


if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=5000, debug=True)
