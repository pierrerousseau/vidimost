"""Pages de Vidimost."""

from flask import Flask, render_template

# Seuls noms d'hôte acceptés. Un site malveillant peut faire pointer son propre
# nom vers cette machine : sans ce contrôle, il pourrait lire les données.
TRUSTED_HOSTS = ["127.0.0.1", "localhost"]


def show_home() -> str:
    return render_template("home.html")


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["TRUSTED_HOSTS"] = TRUSTED_HOSTS
    app.add_url_rule("/", view_func=show_home)
    return app
