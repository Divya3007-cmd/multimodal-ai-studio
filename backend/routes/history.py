from flask import Blueprint, jsonify
from backend.extensions import db
from backend.models import PromptHistory

history_bp = Blueprint("history", __name__)


@history_bp.get("/history")
def list_history():
    rows = PromptHistory.query.order_by(PromptHistory.created_at.desc()).limit(100).all()
    return jsonify(history=[r.to_dict() for r in rows])


@history_bp.delete("/history/<int:item_id>")
def delete_history(item_id):
    row = db.session.get(PromptHistory, item_id)
    if not row:
        return jsonify(error="Not found"), 404
    db.session.delete(row)
    db.session.commit()
    return jsonify(message="Deleted")
