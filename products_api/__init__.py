from flask import Flask

from .config import CONFIG_MAP, DevelopmentConfig
from .extensions import db, migrate


def create_app(config_name="development"):
    app = Flask(__name__)
    config_class = CONFIG_MAP.get(config_name.lower(), DevelopmentConfig)
    app.config.from_object(config_class)

    db.init_app(app)
    migrate.init_app(app, db)

    from . import models  # noqa: F401

    from .api import api_bp
    app.register_blueprint(api_bp)

    return app
