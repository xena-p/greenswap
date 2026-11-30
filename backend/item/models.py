from datetime import datetime, timezone

from bson.objectid import ObjectId

from db import items_col, users_col


def _now():
    return datetime.now(timezone.utc)


def _owner_info(user_id):
    """Public info about an item's owner (no email)."""
    try:
        user = users_col.find_one({"_id": ObjectId(user_id)})
    except Exception:
        return None
    if not user:
        return None
    return {
        "user_id": str(user["_id"]),
        "username": user.get("username"),
        "profile": user.get("profile", {}),
        "stats": user.get("stats", {}),
    }


def _serialize(item, with_owner=False):
    item["_id"] = str(item["_id"])
    item["user_id"] = str(item["user_id"])
    if with_owner:
        owner = _owner_info(item["user_id"])
        if owner:
            item["owner"] = owner
    return item


class Item:
    @staticmethod
    def create_item(user_id, item_data):
        """Create a new item"""
        try:
            now = _now()
            item = {
                "user_id": ObjectId(user_id),
                "title": item_data.get("title"),
                "description": item_data.get("description"),
                "category": item_data.get("category"),
                "condition": item_data.get("condition"),
                "location": item_data.get("location"),
                "images": item_data.get("images", []),
                "status": "available",  # available, exchanged, removed
                "created_at": now,
                "updated_at": now,
                "likes": [],
                "likes_count": 0,
            }
            result = items_col.insert_one(item)
            users_col.update_one({"_id": ObjectId(user_id)}, {"$inc": {"stats.items_posted": 1}})
            return {"message": "Item created successfully", "item_id": str(result.inserted_id)}, 200
        except Exception as e:
            return {"error": f"Failed to create item: {str(e)}"}, 400

    @staticmethod
    def get_owner_id(item_id):
        """Return the owner's user id as a string, or None if the item doesn't exist."""
        try:
            item = items_col.find_one({"_id": ObjectId(item_id)}, {"user_id": 1})
        except Exception:
            return None
        return str(item["user_id"]) if item else None

    @staticmethod
    def get_items_for_user(user_id, exclude_user=True):
        """Get items for browsing (excluding user's own items)"""
        try:
            query = {"status": "available"}
            if exclude_user:
                query["user_id"] = {"$ne": ObjectId(user_id)}
            items = list(items_col.find(query).sort("created_at", -1))
            return [_serialize(item, with_owner=True) for item in items], 200
        except Exception:
            return [], 400

    @staticmethod
    def get_user_items(user_id):
        """Get items posted by a specific user"""
        try:
            items = list(items_col.find({"user_id": ObjectId(user_id)}).sort("created_at", -1))
            return [_serialize(item) for item in items], 200
        except Exception:
            return [], 400

    @staticmethod
    def get_item_by_id(item_id):
        """Get a specific item by ID"""
        try:
            item = items_col.find_one({"_id": ObjectId(item_id)})
        except Exception:
            return None, 400
        if not item:
            return None, 404
        return _serialize(item, with_owner=True), 200

    @staticmethod
    def like_item(item_id, user_id):
        """Like an item"""
        try:
            item = items_col.find_one({"_id": ObjectId(item_id)})
            if not item:
                return {"error": "Item not found"}, 404
            if str(item["user_id"]) == user_id:
                return {"error": "You can't like your own item"}, 400

            # Only matches if the user hasn't liked it yet, so the count can't double up.
            result = items_col.update_one(
                {"_id": item["_id"], "likes": {"$ne": user_id}},
                {"$push": {"likes": user_id}, "$inc": {"likes_count": 1}},
            )
            if result.modified_count == 0:
                return {"message": "Already liked"}, 200

            users_col.update_one({"_id": item["user_id"]}, {"$inc": {"stats.likes_received": 1}})
            return {"message": "Item liked successfully"}, 200
        except Exception as e:
            return {"error": f"Failed to like item: {str(e)}"}, 400

    @staticmethod
    def unlike_item(item_id, user_id):
        """Unlike an item"""
        try:
            item = items_col.find_one({"_id": ObjectId(item_id)}, {"user_id": 1})
            if not item:
                return {"error": "Item not found"}, 404

            # Only matches if the user actually liked it, so the count can't go negative.
            result = items_col.update_one(
                {"_id": item["_id"], "likes": user_id},
                {"$pull": {"likes": user_id}, "$inc": {"likes_count": -1}},
            )
            if result.modified_count == 0:
                return {"message": "Item was not liked"}, 200

            users_col.update_one({"_id": item["user_id"]}, {"$inc": {"stats.likes_received": -1}})
            return {"message": "Item unliked successfully"}, 200
        except Exception as e:
            return {"error": f"Failed to unlike item: {str(e)}"}, 400

    @staticmethod
    def pass_item(item_id, user_id):
        """Pass on an item (not tracked yet)"""
        return {"message": "Item passed"}, 200

    @staticmethod
    def get_liked_items(user_id):
        """Get items liked by a user"""
        try:
            items = list(items_col.find({"likes": user_id, "status": "available"}).sort("created_at", -1))
            return [_serialize(item, with_owner=True) for item in items], 200
        except Exception:
            return [], 400

    @staticmethod
    def get_mutual_likes(user_id):
        """Get pairs of items where two users liked each other's items"""
        try:
            liked_items = list(items_col.find({"likes": user_id, "status": "available"}))
            user_items = list(items_col.find({"user_id": ObjectId(user_id), "status": "available"}))

            matches = []
            owners = {}
            for liked_item in liked_items:
                liked_item_id = str(liked_item["_id"])
                liked_item_owner = str(liked_item["user_id"])

                # Did the owner of the liked item also like one of this user's items?
                for user_item in user_items:
                    if liked_item_owner not in user_item.get("likes", []):
                        continue
                    if liked_item_owner not in owners:
                        owners[liked_item_owner] = _owner_info(liked_item_owner) or {}
                    user_item_id = str(user_item["_id"])
                    matches.append({
                        "match_id": f"{liked_item_id}_{user_item_id}",
                        "liked_item": {
                            "id": liked_item_id,
                            "title": liked_item["title"],
                            "description": liked_item["description"],
                            "category": liked_item.get("category"),
                            "location": liked_item.get("location"),
                            "images": liked_item.get("images", []),
                            "owner": owners[liked_item_owner],
                        },
                        "user_item": {
                            "id": user_item_id,
                            "title": user_item["title"],
                            "description": user_item["description"],
                            "category": user_item.get("category"),
                            "location": user_item.get("location"),
                            "images": user_item.get("images", []),
                        },
                        "status": "new",  # new, chatting, completed
                    })

            return matches, 200
        except Exception:
            return [], 400

    @staticmethod
    def update_item_status(item_id, status):
        """Update item status (available, exchanged, removed)"""
        try:
            result = items_col.update_one(
                {"_id": ObjectId(item_id)},
                {"$set": {"status": status, "updated_at": _now()}},
            )
            if result.matched_count == 0:
                return {"error": "Item not found"}, 404
            return {"message": "Item status updated successfully"}, 200
        except Exception as e:
            return {"error": f"Failed to update item status: {str(e)}"}, 400
