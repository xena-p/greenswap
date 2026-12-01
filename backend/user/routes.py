from flask import Blueprint, jsonify, request

from auth import forbidden, is_current_user, login_required
from user.models import User

user_bp = Blueprint("user", __name__)


@user_bp.route("/signup", methods=["POST"])
def signup():
    data = request.get_json(silent=True) or {}
    username = data.get("username")
    email = data.get("email")
    password = data.get("password")

    if not username or not email or not password:
        return jsonify({"error": "Missing username, email, or password"}), 400

    result, status_code = User.signup(username, email, password)
    return jsonify(result), status_code


@user_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    result, status = User.login(data)
    return jsonify(result), status


@user_bp.route("/user/<user_id>", methods=["GET"])
@login_required
def get_user(user_id):
    user = User.get_user_by_id(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404
    if not is_current_user(user_id):
        user.pop("email", None)  # don't expose other people's email addresses
    return jsonify(user), 200


@user_bp.route("/user/<user_id>/profile", methods=["PUT"])
@login_required
def update_user_profile(user_id):
    if not is_current_user(user_id):
        return forbidden()
    if User.is_demo(user_id):
        return jsonify({"error": "The demo account's profile can't be edited. Sign up to get your own!"}), 403

    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Invalid or missing JSON"}), 400

    result, status_code = User.update_profile(user_id, data)
    return jsonify(result), status_code
