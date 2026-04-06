from functools import wraps

from flask import redirect, session, url_for, jsonify, request

import db


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            if request.path.startswith("/api/"):
                return jsonify({"error": "Authentication required"}), 401
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            if request.path.startswith("/api/"):
                return jsonify({"error": "Authentication required"}), 401
            return redirect(url_for("login"))
        if not session.get("is_admin"):
            if request.path.startswith("/api/"):
                return jsonify({"error": "Admin access required"}), 403
            return "Forbidden", 403
        return f(*args, **kwargs)
    return decorated


def check_account_ownership(account_id, session_user_id):
    return int(account_id) == int(session_user_id)


def verify_sufficient_funds(user_id, amount):
    user = db.get_account(user_id)
    if user is None:
        return False, "User not found"
    if user["balance"] < amount:
        return False, "Insufficient funds"
    return True, None
