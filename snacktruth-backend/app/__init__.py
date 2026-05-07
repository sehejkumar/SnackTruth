from flask import Flask
from .extensions import db, migrate, cors
import os
import importlib.util as _importlib_util
from .api.visualizations import visualizations_api

def create_app():
    app = Flask(__name__)
    app.config.from_object("config.Config")

    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "pool_pre_ping": True,
        "pool_recycle": 300,  # optional but recommended
    }
    
    db.init_app(app)
    migrate.init_app(app, db)
    # Configure CORS to allow all origins for API routes
    cors(
        app,
        resources={r"/api/*": {"origins": "*"}},
        methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    )

    from . import models 

    from .routes import api
    app.register_blueprint(api, url_prefix="/api")
    app.register_blueprint(visualizations_api)

    # Optional: seed DB on startup if requested via env
    try:
        seed_flag = os.getenv("SEED_RESET", "0") in {"1", "true", "TRUE", "yes"}
        # Avoid running twice under the Flask reloader: only run in the reloader child
        is_reloader_child = os.environ.get("WERKZEUG_RUN_MAIN") == "true"
        if seed_flag and (is_reloader_child or not app.debug):
            with app.app_context():
                from .seeder import seed_db
                seed_db(reset=True, logger=app.logger)
    except Exception:
        # Do not crash the app on seeding errors; surfaces in logs
        app.logger.exception("Startup seeding failed")
    return app
