from flask import Blueprint, render_template

# Create Blueprint
main_bp = Blueprint("main", __name__)


# Home page
@main_bp.route("/")
def home():
    return render_template("pages/index.html")


# Destinations page
@main_bp.route("/destinations")
def destinations():
    return render_template("pages/destinations.html")


# Gallery page
@main_bp.route("/gallery")
def gallery():
    return render_template("pages/gallery.html")


# Packages page
@main_bp.route("/packages")
def packages():
    return render_template("pages/packages.html")


# Contact page
@main_bp.route("/contact")
def contact():
    return render_template("pages/contact.html")


# Register routes
def register_routes(app):
    app.register_blueprint(main_bp)