"""Flask 应用工厂"""
import logging
from flask import Flask
from flask_cors import CORS
from backend.config import Config
from backend.models.task import init_db
from backend.api.routes import api_bp
from backend.api.auth_routes import auth_bp
from backend.api.project_routes import project_bp

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def create_app() -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)

    # CORS: 仅允许配置的前端域名
    origins = Config.CORS_ORIGINS.split(",")
    CORS(app, resources={r"/api/*": {"origins": origins}})

    # Rate Limiting
    try:
        from flask_limiter import Limiter
        from flask_limiter.util import get_remote_address
        limiter = Limiter(
            key_func=get_remote_address,
            default_limits=["200 per day", "50 per hour"],
            storage_uri="memory://",
        )
        limiter.init_app(app)
        logger.info("Rate limiting enabled (memory storage)")
    except ImportError:
        logger.warning("flask-limiter not installed, rate limiting disabled")

    with app.app_context():
        init_db()

    app.register_blueprint(api_bp, url_prefix="/api")
    app.register_blueprint(auth_bp, url_prefix="/api")
    app.register_blueprint(project_bp, url_prefix="/api")
    return app


if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=5000, debug=True)
