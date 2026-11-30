from datetime import datetime, timezone

from bson.objectid import ObjectId

from db import exchanges_col, items_col, users_col


def _now():
    return datetime.now(timezone.utc)


def _stringify_ids(exchange):
    for key in ("_id", "user1_id", "user2_id", "item1_id", "item2_id"):
        exchange[key] = str(exchange[key])
    return exchange


class Exchange:
    @staticmethod
    def create_exchange(user1_id, user2_id, item1_id, item2_id, status="pending"):
        """Create a new exchange: user1 offers item1 in return for user2's item2."""
        try:
            item1 = items_col.find_one({"_id": ObjectId(item1_id)}, {"user_id": 1})
            item2 = items_col.find_one({"_id": ObjectId(item2_id)}, {"user_id": 1})
            if not item1 or not item2:
                return {"error": "Item not found"}, 404
            if str(item1["user_id"]) != user1_id or str(item2["user_id"]) != user2_id:
                return {"error": "Each item must belong to its user in the exchange"}, 400

            now = _now()
            exchange = {
                "user1_id": ObjectId(user1_id),
                "user2_id": ObjectId(user2_id),
                "item1_id": ObjectId(item1_id),
                "item2_id": ObjectId(item2_id),
                "status": status,  # pending, confirmed, completed, cancelled
                "created_at": now,
                "updated_at": now,
                "messages": [],
                "completion_date": None,
            }
            result = exchanges_col.insert_one(exchange)
            return {"message": "Exchange created successfully", "exchange_id": str(result.inserted_id)}, 200
        except Exception as e:
            return {"error": f"Failed to create exchange: {str(e)}"}, 400

    @staticmethod
    def get_participants(exchange_id):
        """Return (user1_id, user2_id) as strings, or None if the exchange doesn't exist."""
        try:
            exchange = exchanges_col.find_one({"_id": ObjectId(exchange_id)}, {"user1_id": 1, "user2_id": 1})
        except Exception:
            return None
        if not exchange:
            return None
        return str(exchange["user1_id"]), str(exchange["user2_id"])

    @staticmethod
    def get_user_exchanges(user_id):
        """Get all exchanges for a user, with item and user details"""
        try:
            exchanges = list(exchanges_col.find({
                "$or": [
                    {"user1_id": ObjectId(user_id)},
                    {"user2_id": ObjectId(user_id)},
                ]
            }).sort("created_at", -1))

            for exchange in exchanges:
                for n in ("1", "2"):
                    item = items_col.find_one({"_id": exchange[f"item{n}_id"]})
                    if item:
                        exchange[f"item{n}_details"] = {
                            "title": item["title"],
                            "description": item["description"],
                            "category": item.get("category"),
                            "location": item.get("location"),
                            "images": item.get("images", []),
                        }
                    user = users_col.find_one({"_id": exchange[f"user{n}_id"]})
                    if user:
                        exchange[f"user{n}_details"] = {
                            "username": user["username"],
                            "profile": user.get("profile", {}),
                            "stats": user.get("stats", {}),
                        }
                _stringify_ids(exchange)

            return exchanges, 200
        except Exception:
            return [], 400

    @staticmethod
    def update_exchange_status(exchange_id, status):
        """Update exchange status"""
        try:
            update_data = {"status": status, "updated_at": _now()}
            if status == "completed":
                update_data["completion_date"] = _now()

            result = exchanges_col.update_one({"_id": ObjectId(exchange_id)}, {"$set": update_data})
            if result.matched_count == 0:
                return {"error": "Exchange not found"}, 404
            return {"message": "Exchange status updated successfully"}, 200
        except Exception as e:
            return {"error": f"Failed to update exchange status: {str(e)}"}, 400

    @staticmethod
    def add_exchange_message(exchange_id, user_id, message):
        """Add a message to an exchange"""
        try:
            message_data = {"user_id": user_id, "message": message, "timestamp": _now()}
            result = exchanges_col.update_one(
                {"_id": ObjectId(exchange_id)},
                {"$push": {"messages": message_data}},
            )
            if result.modified_count == 0:
                return {"error": "Failed to add message"}, 400
            return {"message": "Message added successfully"}, 200
        except Exception as e:
            return {"error": f"Failed to add message: {str(e)}"}, 400

    @staticmethod
    def get_exchange_by_id(exchange_id):
        """Get a specific exchange by ID"""
        try:
            exchange = exchanges_col.find_one({"_id": ObjectId(exchange_id)})
        except Exception:
            return None, 400
        if not exchange:
            return None, 404
        return _stringify_ids(exchange), 200

    @staticmethod
    def complete_exchange(exchange_id):
        """Mark an exchange as completed and update item statuses"""
        try:
            exchange = exchanges_col.find_one({"_id": ObjectId(exchange_id)})
            if not exchange:
                return {"error": "Exchange not found"}, 404

            now = _now()
            result = exchanges_col.update_one(
                {"_id": exchange["_id"], "status": {"$ne": "completed"}},
                {"$set": {"status": "completed", "completion_date": now, "updated_at": now}},
            )
            if result.modified_count == 0:
                return {"error": "Exchange is already completed"}, 400

            items_col.update_many(
                {"_id": {"$in": [exchange["item1_id"], exchange["item2_id"]]}},
                {"$set": {"status": "exchanged", "updated_at": now}},
            )
            users_col.update_many(
                {"_id": {"$in": [exchange["user1_id"], exchange["user2_id"]]}},
                {"$inc": {"stats.items_exchanged": 1}},
            )
            return {"message": "Exchange completed successfully"}, 200
        except Exception as e:
            return {"error": f"Failed to complete exchange: {str(e)}"}, 400
