import os
from flask import Flask

from routes import register_routes
from contact import contact_bp
from auth import register_auth


# Create the main Flask application
app = Flask(__name__)


# Configure secret key and secure session cookie defaults
app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    "development-secret-key-change-before-deployment"
)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# Prevent stale browser caching of CSS/assets and reload templates automatically
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0
app.config["TEMPLATES_AUTO_RELOAD"] = True


@app.url_defaults
def add_static_cache_buster(endpoint, values):
    """Append file mtime to static URLs so CSS and asset changes reflect immediately."""
    if endpoint == "static" and "filename" in values and app.static_folder:
        file_path = os.path.join(app.static_folder, *values["filename"].split("/"))
        if os.path.isfile(file_path):
            values.setdefault("v", int(os.stat(file_path).st_mtime))


# Register website page routes
register_routes(app)


# Register authentication routes and user session hooks
register_auth(app)


# Register contact form routes
app.register_blueprint(contact_bp)


# Start the application
if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )
