"""
CrowdSense — Application Entry Point

Bootstraps the Flask app, registers the blueprint, and starts the server.
All business logic lives in dedicated modules:
  - config.py     → settings
  - detector.py   → YOLOv8 detection
  - alerting.py   → email / CSV / snapshot
  - streaming.py  → frame generator & shared state
  - routes.py     → Flask route handlers
"""

import os
from flask import Flask

import config
from alerting import init_log_file
from routes import bp


def create_app():
    """Application factory."""
    config.setup_logging()

    app = Flask(__name__)
    app.secret_key = config.SECRET_KEY

    # Ensure output directories exist
    os.makedirs(config.SNAPSHOT_DIR, exist_ok=True)
    os.makedirs(config.UPLOAD_DIR, exist_ok=True)

    # Ensure alert log CSV has headers
    init_log_file()

    # Register all routes
    app.register_blueprint(bp)

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(
        debug=False,
        threaded=True,
        host=config.HOST,
        port=config.PORT,
    )
