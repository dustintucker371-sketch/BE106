from flask import Flask, jsonify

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

    @app.get("/health")
    def health_check():
        return jsonify({"status": "ok"}), 200

    def error_response(code: str, message: str, status: int):
        return jsonify({"code": code, "message": message}), status

    @app.errorhandler(400)
    def handle_bad_request(err):
        return error_response("BAD_REQUEST", "Bad request.", 400)

    @app.errorhandler(404)
    def handle_not_found(err):
        return error_response("NOT_FOUND", "Resource not found.", 404)

    @app.errorhandler(405)
    def handle_method_not_allowed(err):
        return error_response("METHOD_NOT_ALLOWED", "Method not allowed.", 405)

    @app.errorhandler(500)
    def handle_internal_server_error(err):
        return error_response("INTERNAL_SERVER_ERROR", "An internal error occurred.", 500)

    return app
