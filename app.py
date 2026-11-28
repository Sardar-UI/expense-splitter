import os
import smtplib
from datetime import date
from email.mime.text import MIMEText
from flask import Flask, flash, redirect, render_template, request, session
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash
from cs50 import SQL
from dotenv import load_dotenv

from helpers import login_required, simplify_debts
from translations import TRANSLATIONS, CURRENCIES

load_dotenv()
MAIL_USERNAME = os.environ.get("MAIL_USERNAME")
MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD")
print(f"DEBUG: username={MAIL_USERNAME}, password_length={len(MAIL_PASSWORD) if MAIL_PASSWORD else 'None'}")

app = Flask(__name__)
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

db = SQL("sqlite:///expense.db")


@app.template_filter('commas')
def commas_filter(value):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return value
    if value == int(value):
        return "{:,}".format(int(value))
    return "{:,.2f}".format(value)


@app.before_request
def set_language():
    if "lang" not in session:
        session["lang"] = "en"


@app.context_processor
def inject_translation():
    lang = session.get("lang", "en")
    def t(key):
        return TRANSLATIONS.get(lang, TRANSLATIONS["en"]).get(key, key)
    return dict(t=t, lang=lang, dir="rtl" if lang == "fa" else "ltr")


@app.route("/set_language/<lang_code>")
def set_language_route(lang_code):
    if lang_code in TRANSLATIONS:
        session["lang"] = lang_code
    return redirect(request.referrer or "/")


@app.after_request
def after_request(response):
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    return response


def send_invoice_email(to_email, person_name, amount, currency, description, app_name="SplitEase"):
    subject = f"Payment Reminder — {app_name}"
    body = f"""Hi {person_name},

You owe {amount} {currency} for: {description}

Please settle this amount at your earliest convenience.

— Sent via {app_name}
"""
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = MAIL_USERNAME
    msg["To"] = to_email

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(MAIL_USERNAME, MAIL_PASSWORD)
        server.sendmail(MAIL_USERNAME, [to_email], msg.as_string())


def compute_balance(user_id, person_id):
    paid = db.execute(
        "SELECT COALESCE(SUM(amount), 0) AS t FROM expenses WHERE paid_by = ? AND user_id = ?",
        person_id, user_id
    )[0]["t"]
    owed = db.execute("""
        SELECT COALESCE(SUM(share_amount), 0) AS t FROM expense_splits
        JOIN expenses ON expense_splits.expense_id = expenses.id
        WHERE expense_splits.person_id = ? AND expenses.user_id = ?
    """, person_id, user_id)[0]["t"]
    settled_paid = db.execute(
        "SELECT COALESCE(SUM(amount), 0) AS t FROM settlements WHERE payer_id = ? AND user_id = ?",
        person_id, user_id
    )[0]["t"]
    settled_received = db.execute(
        "SELECT COALESCE(SUM(amount), 0) AS t FROM settlements WHERE payee_id = ? AND user_id = ?",
        person_id, user_id
    )[0]["t"]
    return round(paid - owed + settled_paid - settled_received, 2)


def save_expense_splits(expense_id, split_mode, participants, amount, form):
    shares = {}
    if split_mode == "custom":
        for pid in participants:
            raw = form.get(f"custom_share_{pid}", "0")
            try:
                shares[pid] = float(raw or 0)
            except ValueError:
                shares[pid] = 0.0
        total = round(sum(shares.values()), 2)
    else:
        equal_share = round(amount / len(participants), 2) if participants else 0
        for pid in participants:
            shares[pid] = equal_share
        total = amount

    for pid, share_amount in shares.items():
        db.execute(
            "INSERT INTO expense_splits (expense_id, person_id, share_amount) VALUES (?, ?, ?)",
            expense_id, int(pid), share_amount
        )
    return total


# ---------- Auth ----------

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        confirmation = request.form.get("confirmation")

        if not username or not password:
            flash("all_fields_required")
            return redirect("/register")
        if password != confirmation:
            flash("passwords_no_match")
            return redirect("/register")

        try:
            user_id = db.execute(
                "INSERT INTO users (username, hash) VALUES (?, ?)",
                username, generate_password_hash(password)
            )
        except Exception:
            flash("username_taken")
            return redirect("/register")

        session["user_id"] = user_id
        return redirect("/")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    lang_backup = session.get("lang")
    session.clear()
    if lang_backup:
        session["lang"] = lang_backup

    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        rows = db.execute("SELECT * FROM users WHERE username = ?", username)

        if len(rows) != 1 or not check_password_hash(rows[0]["hash"], password):
            flash("invalid_credentials")
            return redirect("/login")

        session["user_id"] = rows[0]["id"]
        return redirect("/")

    return render_template("login.html")


@app.route("/logout")
def logout():
    lang_backup = session.get("lang")
    session.clear()
    if lang_backup:
        session["lang"] = lang_backup
    return redirect("/login")


# ---------- Home ----------

@app.route("/")
@login_required
def index():
    user_id = session["user_id"]
    people = db.execute("SELECT * FROM people WHERE user_id = ?", user_id)

    balances = {}
    for p in people:
        balances[p["id"]] = compute_balance(user_id, p["id"])

    expenses = db.execute("""
        SELECT expenses.*, people.name AS payer FROM expenses
        JOIN people ON expenses.paid_by = people.id
        WHERE expenses.user_id = ? ORDER BY date DESC, expenses.id DESC
    """, user_id)

    return render_template("index.html", people=people, balances=balances, expenses=expenses)


# ---------- People ----------

@app.route("/people", methods=["GET", "POST"])
@login_required
def people():
    user_id = session["user_id"]
    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email")
        if not name:
            flash("name_required")
            return redirect("/people")
        db.execute("INSERT INTO people (user_id, name, email) VALUES (?, ?, ?)", user_id, name, email)
        return redirect("/people")

    people_list = db.execute("SELECT * FROM people WHERE user_id = ?", user_id)
    return render_template("people.html", people=people_list)


@app.route("/people/edit/<int:person_id>", methods=["POST"])
@login_required
def edit_person(person_id):
    user_id = session["user_id"]
    new_name = request.form.get("name")
    new_email = request.form.get("email")

    if not new_name:
        flash("name_required")
        return redirect("/people")

    owner = db.execute("SELECT * FROM people WHERE id = ? AND user_id = ?", person_id, user_id)
    if not owner:
        flash("not_authorized")
        return redirect("/people")

    db.execute("UPDATE people SET name = ?, email = ? WHERE id = ? AND user_id = ?",
               new_name, new_email, person_id, user_id)
    return redirect("/people")


@app.route("/people/delete/<int:person_id>", methods=["POST"])
@login_required
def delete_person(person_id):
    user_id = session["user_id"]

    owner = db.execute("SELECT * FROM people WHERE id = ? AND user_id = ?", person_id, user_id)
    if not owner:
        flash("not_authorized")
        return redirect("/people")

    expenses_paid = db.execute("SELECT id FROM expenses WHERE paid_by = ? AND user_id = ?", person_id, user_id)
    for e in expenses_paid:
        db.execute("DELETE FROM expense_splits WHERE expense_id = ?", e["id"])
    db.execute("DELETE FROM expenses WHERE paid_by = ? AND user_id = ?", person_id, user_id)
    db.execute("DELETE FROM expense_splits WHERE person_id = ?", person_id)
    db.execute("DELETE FROM settlements WHERE payer_id = ? OR payee_id = ?", person_id, person_id)
    db.execute("DELETE FROM people WHERE id = ? AND user_id = ?", person_id, user_id)

    return redirect("/people")


# ---------- Expenses ----------

@app.route("/add_expense", methods=["GET", "POST"])
@login_required
def add_expense():
    user_id = session["user_id"]
    people_list = db.execute("SELECT * FROM people WHERE user_id = ?", user_id)

    if request.method == "POST":
        description = request.form.get("description")
        currency = request.form.get("currency")
        paid_by = request.form.get("paid_by")
        participants = request.form.getlist("participants")
        split_mode = request.form.get("split_mode", "equal")
        amount_field = request.form.get("amount", "0")

        if not description or not paid_by or not participants:
            flash("all_fields_required")
            return redirect("/add_expense")

        try:
            amount_field = float(amount_field)
        except ValueError:
            amount_field = 0.0

        expense_id = db.execute(
            "INSERT INTO expenses (user_id, description, amount, currency, paid_by, date) VALUES (?, ?, ?, ?, ?, ?)",
            user_id, description, amount_field, currency, int(paid_by), date.today().isoformat()
        )

        total = save_expense_splits(expense_id, split_mode, participants, amount_field, request.form)
        db.execute("UPDATE expenses SET amount = ? WHERE id = ?", total, expense_id)

        return redirect("/")

    return render_template("add_expense.html", people=people_list, currencies=CURRENCIES)


@app.route("/edit_expense/<int:expense_id>", methods=["GET", "POST"])
@login_required
def edit_expense(expense_id):
    user_id = session["user_id"]
    expense = db.execute("SELECT * FROM expenses WHERE id = ? AND user_id = ?", expense_id, user_id)
    if not expense:
        flash("not_authorized")
        return redirect("/")
    expense = expense[0]

    people_list = db.execute("SELECT * FROM people WHERE user_id = ?", user_id)

    if request.method == "POST":
        description = request.form.get("description")
        currency = request.form.get("currency")
        paid_by = request.form.get("paid_by")
        participants = request.form.getlist("participants")
        split_mode = request.form.get("split_mode", "equal")
        amount_field = request.form.get("amount", "0")

        if not description or not paid_by or not participants:
            flash("all_fields_required")
            return redirect(f"/edit_expense/{expense_id}")

        try:
            amount_field = float(amount_field)
        except ValueError:
            amount_field = 0.0

        db.execute("DELETE FROM expense_splits WHERE expense_id = ?", expense_id)
        total = save_expense_splits(expense_id, split_mode, participants, amount_field, request.form)

        db.execute(
            "UPDATE expenses SET description = ?, amount = ?, currency = ?, paid_by = ? WHERE id = ? AND user_id = ?",
            description, total, currency, int(paid_by), expense_id, user_id
        )
        return redirect("/")

    current_splits = db.execute("SELECT * FROM expense_splits WHERE expense_id = ?", expense_id)
    split_map = {s["person_id"]: s["share_amount"] for s in current_splits}
    participant_ids = list(split_map.keys())
    is_equal = len(set(split_map.values())) <= 1

    return render_template(
        "edit_expense.html",
        expense=expense,
        people=people_list,
        currencies=CURRENCIES,
        split_map=split_map,
        participant_ids=participant_ids,
        is_equal=is_equal
    )


@app.route("/delete_expense/<int:expense_id>", methods=["POST"])
@login_required
def delete_expense(expense_id):
    user_id = session["user_id"]
    owner = db.execute("SELECT * FROM expenses WHERE id = ? AND user_id = ?", expense_id, user_id)
    if not owner:
        flash("not_authorized")
        return redirect("/")

    db.execute("DELETE FROM expense_splits WHERE expense_id = ?", expense_id)
    db.execute("DELETE FROM expenses WHERE id = ? AND user_id = ?", expense_id, user_id)
    return redirect("/")


# ---------- Settle up ----------

@app.route("/settle")
@login_required
def settle():
    user_id = session["user_id"]
    people_list = db.execute("SELECT * FROM people WHERE user_id = ?", user_id)

    balances = {}
    names = {}
    for p in people_list:
        balances[p["id"]] = compute_balance(user_id, p["id"])
        names[p["id"]] = p["name"]

    raw_transactions = simplify_debts(balances)
    transactions = [
        (debtor_id, names[debtor_id], creditor_id, names[creditor_id], amount)
        for debtor_id, creditor_id, amount in raw_transactions
    ]

    return render_template("settle.html", transactions=transactions)


@app.route("/mark_settled", methods=["POST"])
@login_required
def mark_settled():
    user_id = session["user_id"]
    payer_id = request.form.get("payer_id")
    payee_id = request.form.get("payee_id")
    amount = request.form.get("amount")

    if not payer_id or not payee_id or not amount:
        flash("all_fields_required")
        return redirect("/settle")

    payer = db.execute("SELECT * FROM people WHERE id = ? AND user_id = ?", payer_id, user_id)
    payee = db.execute("SELECT * FROM people WHERE id = ? AND user_id = ?", payee_id, user_id)
    if not payer or not payee:
        flash("not_authorized")
        return redirect("/settle")

    db.execute(
        "INSERT INTO settlements (user_id, payer_id, payee_id, amount, date) VALUES (?, ?, ?, ?, ?)",
        user_id, int(payer_id), int(payee_id), float(amount), date.today().isoformat()
    )
    flash("marked_settled")
    return redirect("/settle")


# ---------- Invoice ----------

@app.route("/send_invoice/<int:person_id>", methods=["POST"])
@login_required
def send_invoice(person_id):
    user_id = session["user_id"]
    person = db.execute("SELECT * FROM people WHERE id = ? AND user_id = ?", person_id, user_id)

    if not person:
        flash("not_authorized")
        return redirect("/")
    person = person[0]

    if not person["email"]:
        flash("no_email_on_file")
        return redirect("/")

    balance = compute_balance(user_id, person_id)

    if balance >= 0:
        flash("all_settled")
        return redirect("/")

    try:
        send_invoice_email(person["email"], person["name"], -balance, "IRT", "Outstanding balance")
        flash("invoice_sent")
    except Exception as e:
        print(f"EMAIL ERROR: {e}")
        flash("invoice_failed")

    return redirect("/")


if __name__ == "__main__":
    app.run(debug=True)
