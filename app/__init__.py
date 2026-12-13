import os
from flask import Flask
from app.routes import main

def create_app():
    app = Flask(__name__)

    # Required so Flask's flash() messages can use session cookies safely
    app.secret_key = os.environ.get("SECRET_KEY", "cloudvault-local-dev-key")

    # Point to D:\cloudvault\uploads (one level above app/)
    base_dir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    upload_folder = os.path.join(base_dir, "uploads")
    os.makedirs(upload_folder, exist_ok=True)

    app.config["UPLOAD_FOLDER"] = upload_folder
    app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB limit

    app.register_blueprint(main)
    return app