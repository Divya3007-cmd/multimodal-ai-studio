import os
from flask import Flask
from flask_cors import CORS

from config import Config, BASE_DIR
from backend.extensions import db
from backend.routes.ai import ai_bp
from backend.routes.history import history_bp
from backend.routes.pages import pages_bp


BUILD = "2026-10-01-text-translate-v8"


def create_app():
    app = Flask(
        __name__,
        template_folder=os.path.join(BASE_DIR, "frontend", "templates"),
        static_folder=os.path.join(BASE_DIR, "frontend", "static"),
        instance_path=os.path.join(BASE_DIR, "instance"),
    )
    app.config.from_object(Config)
    app.config["BUILD"] = BUILD

    for folder in (app.instance_path, Config.UPLOAD_FOLDER, Config.GENERATED_FOLDER):
        os.makedirs(folder, exist_ok=True)

    CORS(app)
    db.init_app(app)

    app.register_blueprint(pages_bp)
    app.register_blueprint(ai_bp, url_prefix="/api")
    app.register_blueprint(history_bp, url_prefix="/api")

    with app.app_context():
        from backend import models  # noqa: F401  (registers tables)
        db.create_all()

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    print(f"\n  AI Studio (build {BUILD}) running at http://127.0.0.1:{port}\n")
    app.run(host="127.0.0.1", port=port, debug=True, use_reloader=False)
