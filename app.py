from flask import Flask, request, session, redirect, url_for, render_template, jsonify

import config
import db
import auth
import utils

app = Flask(__name__)
app.secret_key = config.SECRET_KEY


@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        user = db.authenticate_user(username, password)
        if user:
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["is_admin"] = user["is_admin"]
            return redirect(url_for("dashboard"))
        return render_template("login.html", error="Invalid credentials")
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        if not username or not password:
            return render_template("login.html", error="Username and password required")
        user = db.create_user(username, password)
        if user is None:
            return render_template("login.html", error="Username already exists")
        return render_template("login.html", success="Account created! Please login.")
    return redirect(url_for("login"))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
@auth.login_required
def dashboard():
    user = db.get_account(session["user_id"])
    transactions = db.get_transactions_for_user(session["user_id"])
    return render_template(
        "dashboard.html",
        username=session["username"],
        user_id=session["user_id"],
        is_admin=session.get("is_admin"),
        balance=user["balance"],
        transactions=transactions,
    )


@app.route("/account/<int:user_id>")
@auth.login_required
def account(user_id):
    if not auth.check_account_ownership(user_id, session["user_id"]):
        return "Forbidden: You can only view your own account", 403
    user = db.get_account(user_id)
    if not user:
        return "Account not found", 404
    transactions = db.get_transactions_for_user(user_id)
    return render_template(
        "dashboard.html",
        username=user["username"],
        user_id=user["id"],
        is_admin=user["is_admin"],
        balance=user["balance"],
        transactions=transactions,
    )


@app.route("/transfer", methods=["POST"])
@auth.login_required
def transfer():
    to_username = request.form.get("to", "")
    amount = request.form.get("amount", "")
    memo = request.form.get("memo", "")

    valid, result = utils.validate_transfer_amount(amount)
    if not valid:
        return _dashboard_with_error(result)

    amount = result

    has_funds, err = auth.verify_sufficient_funds(session["user_id"], amount)
    if not has_funds:
        return _dashboard_with_error(err)

    recipient = db.get_user_by_username(to_username)
    if not recipient:
        return _dashboard_with_error("Recipient not found")

    if recipient["id"] == session["user_id"]:
        return _dashboard_with_error("Cannot transfer to yourself")

    memo = utils.sanitize_html(memo)

    db.execute_transfer(session["user_id"], recipient["id"], amount, memo)
    return redirect(url_for("dashboard"))


@app.route("/search")
@auth.login_required
def search():
    q = request.args.get("q", "")
    if not q:
        return redirect(url_for("dashboard"))

    sanitized_q = utils.sanitize_sql_input(q)
    try:
        transactions = db.search_transactions(session["user_id"], sanitized_q)
    except Exception as e:
        return _dashboard_with_error(f"Search error: {str(e)}")

    user = db.get_account(session["user_id"])
    return render_template(
        "dashboard.html",
        username=session["username"],
        user_id=session["user_id"],
        is_admin=session.get("is_admin"),
        balance=user["balance"],
        transactions=transactions,
        search_query=q,
    )


@app.route("/profile", methods=["POST"])
@auth.login_required
def profile():
    fields = {}
    for key in request.form:
        if key in ("username", "password", "is_admin"):
            fields[key] = request.form[key]

    if fields:
        user = db.update_user_profile(session["user_id"], fields)
        if "username" in fields:
            session["username"] = fields["username"]
        if "is_admin" in fields:
            session["is_admin"] = int(fields["is_admin"])

    return redirect(url_for("dashboard"))


@app.route("/api/search")
@auth.login_required
def api_search():
    q = request.args.get("q", "")
    if not q:
        return jsonify({"transactions": []})

    try:
        transactions = db.search_transactions(session["user_id"], q)
        return jsonify({
            "transactions": [dict(row) for row in transactions]
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/transfer", methods=["POST"])
@auth.login_required
def api_transfer():
    data = request.get_json(silent=True) or {}
    to_username = data.get("to", "")
    amount = data.get("amount", 0)
    memo = data.get("memo", "")

    recipient = db.get_user_by_username(to_username)
    if not recipient:
        return jsonify({"error": "Recipient not found"}), 404

    if recipient["id"] == session["user_id"]:
        return jsonify({"error": "Cannot transfer to yourself"}), 400

    try:
        db.execute_transfer(session["user_id"], recipient["id"], float(amount), memo)
        user = db.get_account(session["user_id"])
        return jsonify({
            "success": True,
            "new_balance": user["balance"],
            "message": f"Transferred ${amount} to {to_username}",
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/account/<int:user_id>/transactions")
@auth.login_required
def api_account_transactions(user_id):
    transactions = db.get_transactions_for_user(user_id)
    user = db.get_account(user_id)
    if not user:
        return jsonify({"error": "Account not found"}), 404
    return jsonify({
        "account": {
            "id": user["id"],
            "username": user["username"],
            "balance": user["balance"],
        },
        "transactions": [dict(row) for row in transactions],
    })


def _dashboard_with_error(error_msg):
    user = db.get_account(session["user_id"])
    transactions = db.get_transactions_for_user(session["user_id"])
    return render_template(
        "dashboard.html",
        username=session["username"],
        user_id=session["user_id"],
        is_admin=session.get("is_admin"),
        balance=user["balance"],
        transactions=transactions,
        error=error_msg,
    )


if __name__ == "__main__":
    db.init_db()
    app.run(debug=config.DEBUG, host="0.0.0.0", port=5000)
