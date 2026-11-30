from flask import Blueprint, g, jsonify, request

from auth import forbidden, is_current_user, login_required

from .models import Exchange

exchange_bp = Blueprint("exchange", __name__)


def _check_participant(exchange_id):
    """Return an error response unless the signed-in user is part of the exchange."""
    participants = Exchange.get_participants(exchange_id)
    if participants is None:
        return jsonify({"error": "Exchange not found"}), 404
    if g.user_id not in participants:
        return forbidden()
    return None


@exchange_bp.route("/exchanges", methods=["POST"])
@login_required
def create_exchange():
    """Propose an exchange: the signed-in user (user1) offers item1 for user2's item2"""
    data = request.get_json(silent=True) or {}
    if data.get("user1_id") and not is_current_user(data["user1_id"]):
        return forbidden()

    user2_id = data.get("user2_id")
    item1_id = data.get("item1_id")
    item2_id = data.get("item2_id")
    if not all([user2_id, item1_id, item2_id]):
        return jsonify({"error": "user2_id, item1_id and item2_id are required"}), 400
    if user2_id == g.user_id:
        return jsonify({"error": "You can't exchange with yourself"}), 400

    result, status_code = Exchange.create_exchange(g.user_id, user2_id, item1_id, item2_id)
    return jsonify(result), status_code


@exchange_bp.route("/exchanges/user/<user_id>", methods=["GET"])
@login_required
def get_user_exchanges(user_id):
    """Get all exchanges for the signed-in user"""
    if not is_current_user(user_id):
        return forbidden()
    exchanges, status_code = Exchange.get_user_exchanges(user_id)
    return jsonify({"exchanges": exchanges}), status_code


@exchange_bp.route("/exchanges/<exchange_id>", methods=["GET"])
@login_required
def get_exchange(exchange_id):
    error = _check_participant(exchange_id)
    if error:
        return error
    exchange, status_code = Exchange.get_exchange_by_id(exchange_id)
    if not exchange:
        return jsonify({"error": "Exchange not found"}), 404
    return jsonify(exchange), status_code


@exchange_bp.route("/exchanges/<exchange_id>/status", methods=["PUT"])
@login_required
def update_exchange_status(exchange_id):
    data = request.get_json(silent=True) or {}
    status = data.get("status")

    if not status:
        return jsonify({"error": "Status required"}), 400
    if status not in ("pending", "confirmed", "completed", "cancelled"):
        return jsonify({"error": "Invalid status"}), 400

    error = _check_participant(exchange_id)
    if error:
        return error

    if status == "completed":
        # Go through the full completion flow so items and stats get updated too.
        result, status_code = Exchange.complete_exchange(exchange_id)
    else:
        result, status_code = Exchange.update_exchange_status(exchange_id, status)
    return jsonify(result), status_code


@exchange_bp.route("/exchanges/<exchange_id>/message", methods=["POST"])
@login_required
def add_exchange_message(exchange_id):
    data = request.get_json(silent=True) or {}
    message = data.get("message")
    if not message:
        return jsonify({"error": "Message required"}), 400

    error = _check_participant(exchange_id)
    if error:
        return error

    result, status_code = Exchange.add_exchange_message(exchange_id, g.user_id, message)
    return jsonify(result), status_code


@exchange_bp.route("/exchanges/<exchange_id>/complete", methods=["POST"])
@login_required
def complete_exchange(exchange_id):
    error = _check_participant(exchange_id)
    if error:
        return error
    result, status_code = Exchange.complete_exchange(exchange_id)
    return jsonify(result), status_code
