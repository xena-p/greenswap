"""Signed bearer-token auth.

Login returns a token; the frontend sends it as `Authorization: Bearer <token>`.
Protected routes read the caller's id from `g.user_id` instead of trusting a
`user_id` sent in the request body or URL.
"""
from functools import wraps

from flask import current_app, g, jsonify, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

TOKEN_MAX_AGE_SECONDS = 60 * 60 * 24 * 7  # 7 days


def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="auth-token")


def generate_token(user_id):
    return _serializer().dumps({"user_id": str(user_id)})


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return jsonify({"error": "Authentication required"}), 401
        try:
            data = _serializer().loads(header[len("Bearer "):], max_age=TOKEN_MAX_AGE_SECONDS)
        except SignatureExpired:
            return jsonify({"error": "Session expired, please sign in again"}), 401
        except BadSignature:
            return jsonify({"error": "Invalid token"}), 401
        g.user_id = data["user_id"]
        return view(*args, **kwargs)

    return wrapper


def is_current_user(user_id):
    return str(user_id) == g.get("user_id")


def forbidden():
    return jsonify({"error": "Not allowed"}), 403
