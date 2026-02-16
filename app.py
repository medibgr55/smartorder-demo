"""
SmartOrder Flask application entry point (demo/public version).

Initializes Flask app, configuration, blueprints (customer, kitchen, office, and API),
session storage (Redis), JWT, and global error handlers.
"""

import datetime
from dotenv import load_dotenv
import os
from flask import Flask, render_template
from flask_jwt_extended import JWTManager
import redis
# from module.product.prod_routes import product_bp
from db import BASE_URL, global_cursor
from module.auth.auth_service import TenantNotFoundError
from module.order.order_routes import order_bp
from module.kitchen.kitchen_routes import kitchen_bp
from module.office.office_routes import office_bp
from module.api.kitchen.kitchen_api_routes import api_kitchen_bp
from flask_session import Session

load_dotenv()

app = Flask(__name__)
# Core app initialization and configuration

# app.py / config.py
app.secret_key = os.environ.get("SECRET_KEY_SESSION")
app.config["QRIS_API_TOKEN"] = os.environ.get("PAYMENT_KEY")
app.config["QRISPY_WEBHOOK_SECRET"] = os.getenv("QRISPY_WEBHOOK_SECRET")
app.config["MAIL_HOST"] = "smtp.gmail.com"
app.config["MAIL_PORT"] = 587
app.config["MAIL_USERNAME"] = os.getenv("MAIL_USERNAME", "yourmasil@gmail.com")
app.config["MAIL_PASSWORD"] = os.getenv("MAIL_PASSWORD")
app.config["MAIL_FROM"] = os.getenv("MAIL_FROM", "Medintara Smart Order <yourmail@gmail.com>")
app.config["BASE_URL"] = BASE_URL
app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY")

app.config["WS_API_KEY"] = os.getenv("WS_API_KEY")

app.config["XENDIT_API_KEY_PROD"] = os.getenv("XENDIT_API_KEY_PROD")
app.config["XENDIT_API_KEY_TEST"] = os.getenv("XENDIT_API_KEY_TEST")

app.config["XENDIT_WEBHOOK_TOKENS"] = {
    "SANDBOX": os.getenv("XENDIT_WEBHOOK_TOKEN_TEST"),
    "PROD": os.getenv("XENDIT_WEBHOOK_TOKEN_PROD"),
}

app.config["SESSION_TYPE"] = "redis"
app.config["SESSION_PERMANENT"] = False
app.config["PERMANENT_SESSION_LIFETIME"] = datetime.timedelta(hours=20)
app.config["SESSION_USE_SIGNER"] = True           # biar cookie session id ditandatanganin
app.config["SESSION_KEY_PREFIX"] = "so:"          # prefix key di redis
app.config["SESSION_REDIS"] = redis.Redis(
    host=os.getenv("REDIS_HOST", os.getenv("REDIS_HOST")),
    port=int(os.getenv("REDIS_PORT", "6379")),
    password=os.getenv("REDIS_PASSWORD") or None,
    db=int(os.getenv("REDIS_DB", "0")),
    decode_responses=False,
)


Session(app)
redis_client = app.config["SESSION_REDIS"]

app.json.sort_keys = False
jwt = JWTManager(app)

@app.route("/health")
def health() -> dict:
    """Health check endpoint returning app and database status."""
    try:
        with global_cursor() as cur:
            cur.execute("SELECT 1")
        db = "ok"
    except:
        db = "error"
    return {
        "status": "ok",
        "db": db,
        "time": datetime.datetime.now().isoformat()
    }

@app.route("/")
def index() -> str:
    """Render marketing landing page."""
    return render_template("index.html")

# Register web blueprints
app.register_blueprint(order_bp)
app.register_blueprint(kitchen_bp)
app.register_blueprint(office_bp)

# Register API blueprints
app.register_blueprint(api_kitchen_bp)

# GLOBAL ERROR HANDLER
@app.errorhandler(TenantNotFoundError)
def handle_tenant_not_found(e):
    return render_template(
        "error.html",
        title="Store Not Found",
        message="The store could not be found or the link is invalid."
    ), 404

if __name__ == "__main__":
    app.run(debug=True, host="localhost", port=6600)