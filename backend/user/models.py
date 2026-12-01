import hashlib
import hmac

from bson.objectid import ObjectId
from werkzeug.security import check_password_hash, generate_password_hash

from auth import generate_token
from db import users_col

PROFILE_FIELDS = ("bio", "location", "avatar")


class User:
    @staticmethod
    def _check_password(user, password):
        """Check a password, upgrading old salted-SHA-256 hashes on success."""
        if "salt" in user:
            legacy_hash = hashlib.sha256((password + user["salt"]).encode()).hexdigest()
            if not hmac.compare_digest(legacy_hash, user["password_hash"]):
                return False
            users_col.update_one(
                {"_id": user["_id"]},
                {
                    "$set": {"password_hash": generate_password_hash(password)},
                    "$unset": {"salt": ""},
                },
            )
            return True
        return check_password_hash(user["password_hash"], password)

    @staticmethod
    def signup(username, email, password):
        if users_col.find_one({"username": username}):
            return {"error": "Username already exists"}, 400

        if users_col.find_one({"email": email}):
            return {"error": "Email already exists"}, 400

        user = {
            "username": username,
            "email": email,
            "password_hash": generate_password_hash(password),
            "profile": {
                "bio": "",
                "location": "",
                "avatar": "",
            },
            "stats": {
                "items_posted": 0,
                "items_exchanged": 0,
                "likes_received": 0,
                "rating": 0.0,
            },
        }
        users_col.insert_one(user)
        return {"message": "User created successfully"}, 200

    @staticmethod
    def login(data):
        email = data.get("email", "")
        password = data.get("password", "")

        if not email or not password:
            return {"error": "Email and password required"}, 400

        user = users_col.find_one({"email": email})
        if not user or not User._check_password(user, password):
            return {"error": "Invalid credentials"}, 401

        user_id = str(user["_id"])
        return {
            "user_id": user_id,
            "username": user["username"],
            "email": user["email"],
            "profile": user.get("profile", {}),
            "stats": user.get("stats", {}),
            "token": generate_token(user_id),
        }, 200

    @staticmethod
    def get_user_by_id(user_id):
        try:
            user = users_col.find_one({"_id": ObjectId(user_id)})
        except Exception:
            return None
        if not user:
            return None
        return {
            "user_id": str(user["_id"]),
            "username": user["username"],
            "email": user["email"],
            "profile": user.get("profile", {}),
            "stats": user.get("stats", {}),
        }

    @staticmethod
    def is_demo(user_id):
        """True for the shared public demo account (see seed_demo.py)."""
        try:
            return users_col.count_documents({"_id": ObjectId(user_id), "is_demo": True}, limit=1) > 0
        except Exception:
            return False

    @staticmethod
    def update_profile(user_id, profile_data):
        """Update only the allowed profile fields, leaving the rest untouched."""
        updates = {
            f"profile.{field}": str(profile_data[field])
            for field in PROFILE_FIELDS
            if field in profile_data and profile_data[field] is not None
        }
        if not updates:
            return {"error": f"Nothing to update. Allowed fields: {', '.join(PROFILE_FIELDS)}"}, 400

        try:
            result = users_col.update_one({"_id": ObjectId(user_id)}, {"$set": updates})
        except Exception as e:
            return {"error": f"Failed to update profile: {e}"}, 400

        if result.matched_count == 0:
            return {"error": "User not found"}, 404
        return {"message": "Profile updated successfully"}, 200


# class User:
#    def google_signup(google_user_info):
#    #google_user_info = {
#    #    "google_id": str,
#    #    "email": str,
#    #    "name": str
#    #}
#    existing = collection.find_one({"google_id": google_user_info["google_id"]})
#    if existing:
#        return str(existing["_id"])  #user already exists
#    result = collection.insert_one(google_user_info)
#    return str(result.inserted_id)
#
# def get_user_by_google_id(google_id):
#    return collection.find_one({"google_id": google_id})
