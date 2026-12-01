import os
import uuid

from flask import Blueprint, Response, abort, g, jsonify, request, send_from_directory
from werkzeug.utils import secure_filename

from auth import forbidden, is_current_user, login_required
from db import images_fs

from .models import Item

item_bp = Blueprint("item", __name__)

# Old local-disk uploads (backend/uploads). Only used as a fallback when serving, so images
# uploaded before the move to GridFS still show up locally. See migrate_uploads.py.
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "uploads")
CONTENT_TYPES = {
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "gif": "image/gif",
    "webp": "image/webp",
}


def _extension(filename):
    return filename.rsplit(".", 1)[1].lower() if "." in filename else ""


def allowed_file(filename):
    return _extension(filename) in CONTENT_TYPES


@item_bp.route("/items/upload-image", methods=["POST"])
@login_required
def upload_image():
    """Upload an image for an item"""
    if "image" not in request.files:
        return jsonify({"error": "No image file provided"}), 400

    file = request.files["image"]
    if file.filename == "":
        return jsonify({"error": "No image selected"}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": "Invalid file type"}), 400

    unique_filename = f"{uuid.uuid4()}_{secure_filename(file.filename)}"
    images_fs.put(
        file.stream,
        filename=unique_filename,
        content_type=CONTENT_TYPES[_extension(file.filename)],
        uploaded_by=g.user_id,
    )

    image_url = f"/uploads/{unique_filename}"
    return jsonify({"message": "Image uploaded successfully", "image_url": image_url}), 200


@item_bp.route("/uploads/<filename>")
def uploaded_file(filename):
    """Serve uploaded images (public, since <img> tags can't send auth headers)"""
    stored = images_fs.find_one({"filename": filename})
    if stored is not None:
        response = Response(stored.read(), mimetype=stored.content_type or "application/octet-stream")
        # Filenames are unique and never change, so browsers can cache them for good.
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        return response
    if os.path.isfile(os.path.join(UPLOAD_FOLDER, secure_filename(filename))):
        return send_from_directory(UPLOAD_FOLDER, filename)
    abort(404)


@item_bp.route("/items", methods=["POST"])
@login_required
def create_item():
    """Create a new item owned by the signed-in user"""
    data = request.get_json(silent=True) or {}

    required_fields = ["title", "description", "category", "condition", "location"]
    for field in required_fields:
        if not data.get(field):
            return jsonify({"error": f"Missing required field: {field}"}), 400

    result, status_code = Item.create_item(g.user_id, data)
    return jsonify(result), status_code


@item_bp.route("/items", methods=["GET"])
@login_required
def get_items():
    """Get items for the signed-in user to browse (excludes their own)"""
    items, status_code = Item.get_items_for_user(g.user_id)
    return jsonify({"items": items}), status_code


@item_bp.route("/items/user/<user_id>", methods=["GET"])
@login_required
def get_user_items(user_id):
    """Get items posted by a specific user"""
    items, status_code = Item.get_user_items(user_id)
    return jsonify({"items": items}), status_code


@item_bp.route("/items/<item_id>", methods=["GET"])
@login_required
def get_item(item_id):
    """Get a specific item by ID"""
    item, status_code = Item.get_item_by_id(item_id)
    if not item:
        return jsonify({"error": "Item not found"}), 404
    return jsonify(item), status_code


@item_bp.route("/items/<item_id>/like", methods=["POST"])
@login_required
def like_item(item_id):
    result, status_code = Item.like_item(item_id, g.user_id)
    return jsonify(result), status_code


@item_bp.route("/items/<item_id>/unlike", methods=["POST"])
@login_required
def unlike_item(item_id):
    result, status_code = Item.unlike_item(item_id, g.user_id)
    return jsonify(result), status_code


@item_bp.route("/items/<item_id>/pass", methods=["POST"])
@login_required
def pass_item(item_id):
    result, status_code = Item.pass_item(item_id, g.user_id)
    return jsonify(result), status_code


@item_bp.route("/items/liked/<user_id>", methods=["GET"])
@login_required
def get_liked_items(user_id):
    """Get items liked by the signed-in user"""
    if not is_current_user(user_id):
        return forbidden()
    items, status_code = Item.get_liked_items(user_id)
    return jsonify({"items": items}), status_code


@item_bp.route("/items/matches/<user_id>", methods=["GET"])
@login_required
def get_mutual_matches(user_id):
    """Get mutual matches for the signed-in user"""
    if not is_current_user(user_id):
        return forbidden()
    matches, status_code = Item.get_mutual_likes(user_id)
    return jsonify({"matches": matches}), status_code


@item_bp.route("/items/<item_id>/status", methods=["PUT"])
@login_required
def update_item_status(item_id):
    """Update the status of an item the signed-in user owns"""
    data = request.get_json(silent=True) or {}
    status = data.get("status")

    if not status:
        return jsonify({"error": "Status required"}), 400
    if status not in ("available", "exchanged", "removed"):
        return jsonify({"error": "Invalid status"}), 400

    owner_id = Item.get_owner_id(item_id)
    if owner_id is None:
        return jsonify({"error": "Item not found"}), 404
    if not is_current_user(owner_id):
        return forbidden()

    result, status_code = Item.update_item_status(item_id, status)
    return jsonify(result), status_code
