import os

from dotenv import load_dotenv
from flask import Blueprint, Flask
from flask_cors import CORS

load_dotenv()

from exchange.routes import exchange_bp  # noqa: E402  (db needs env loaded first)
from item.routes import item_bp  # noqa: E402
from user.routes import user_bp  # noqa: E402

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY")
if not app.config["SECRET_KEY"]:
    raise ValueError("SECRET_KEY is not set in backend/.env (see .env.example).")

# Reject request bodies (image uploads) over 5 MB so the free database tier doesn't fill up.
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

# Only the listed frontend origins may call the API from a browser.
cors_origins = [
    o.strip()
    for o in os.environ.get("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")
    if o.strip()
]
CORS(app, origins=cors_origins)

app.register_blueprint(user_bp)
app.register_blueprint(item_bp)
app.register_blueprint(exchange_bp)

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def home():
    return "MongoDB + Flask API is running!"


app.register_blueprint(main_bp)


if __name__ == "__main__":
    app.run(debug=True, port=8000)
