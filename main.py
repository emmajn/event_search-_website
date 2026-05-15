"""Application entrypoint for running the Flask development server."""

from flask import Flask
from views import views
from dotenv import load_dotenv
import os

load_dotenv("environment.env")

# Environment variables loaded


def create_app() -> Flask:
    """Create and configure the Flask application.

    Returns
    -------
    flask.Flask
        Configured Flask application instance with routes registered.
    """

    app = Flask(__name__)

    app.config["SECRET_KEY"] = "secret_key"
    app.config['GOOGLE_MAPS_API'] = os.getenv('GOOGLE_MAPS_API')
    app.config['TICKET_MASTER_API'] = os.getenv('TICKET_MASTER_API')
    app.config['IPINFO_API'] = os.getenv('IPINFO_API')
    app.config['FLASK_DEBUG'] = os.getenv('FLASK_DEBUG')
    
    # App config set
    app.register_blueprint(views, url_prefix="/")
    return app


# Create the app instance for gunicorn
app: Flask = create_app()

if __name__ == "__main__":
    # Only enable debug mode in development
    app.run()
