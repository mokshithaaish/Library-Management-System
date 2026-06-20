from flask import Flask, render_template, request, redirect, url_for, session, flash, Response
from datetime import date, timedelta
from functools import wraps
from dotenv import load_dotenv
import os
import db
import csv
import io

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "greenleaf-library-secret-key-change-this-in-production")


# ── AUTH GUARDS ────────────────────────────────────────────────────────────────
def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if session.get("role") != "admin":
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


def student_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if session.get("role") != "student":
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


# ── LOGIN / LOGOUT ─────────────────────────────────────────────────────────────
@app.route("/", methods=["GET"])
def index():
    if session.get("role") == "admin":
        return redirect(url_for("admin_dashboard"))
    if session.get("role") == "student":
        return redirect(url_for("student_dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        login_type = request.form.get("login_type")
        if login_type == "admin":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            admin = db.authenticate_admin(username, password)
            if admin:
                session["role"] = "admin"
                session["user_id"] = admin["admin_id"]
                session["full_name"] = admin["full_name"]
                return redirect(url_for("admin_dashboard"))
            flash("Invalid username or password.", "error")
        else:
            roll = request.form.get("roll_number", "").strip()
            password = request.form.get("password", "")
            student = db.authenticate_student(roll, password)
            if student:
                session["role"] = "student"
                session["user_id"] = student["student_id"]
                session["full_name"] = student["full_name"]
                session["roll_number"] = student["roll_number"]
                return redirect(url_for("student_dashboard"))
            flash("Invalid roll number or password.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ══════════════════════════════════════════════════════════════════════════════
# ADMIN ROUTES
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/admin/dashboard")
@admin_required
def admin_dashboard():
    db.update_overdue_status()
    stats = db.get_stats()
    active_issues = db.get_active_issues()[:6]
    overdue = db.get_overdue_books()
    return render_template(
        "admin_dashboard.html",
        stats=stats,
        active_issues=active_issues,
        overdue=overdue,
        today=date.today().strftime("%d %B %Y"),
    )


@app.route("/admin/students")
@admin_required
def admin_students():
    students = db.get_all_students()
    return render_template("admin_students.html", students=students)


@app.route("/admin/students/add", methods=["POST"])
@admin_required
def admin_students_add():
    roll = request.form.get("roll_number", "").strip()
    name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip()
    phone = request.form.get("phone", "").strip()
    dept = request.form.get("department", "").strip()
    year = request.form.get("year_of_study", 1)
    if roll and name:
        try:
            db.add_student(roll, name, email, phone, dept, year, roll)
            return render_template(
                "admin_student_added.html",
                roll_number=roll,
                full_name=name,
                password=roll,
            )
        except Exception as e:
            flash(f"Error: {e}", "error")
    else:
        flash("Roll number and name are required.", "error")
    return redirect(url_for("admin_students"))


@app.route("/admin/students/<int:student_id>/edit", methods=["POST"])
@admin_required
def admin_students_edit(student_id):
    roll = request.form.get("roll_number", "").strip()
    name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip()
    phone = request.form.get("phone", "").strip()
    dept = request.form.get("department", "").strip()
    year = request.form.get("year_of_study", 1)
    active = 1 if request.form.get("is_active") == "on" else 0
    try:
        db.update_student(student_id, roll, name, email, phone, dept, year, active)
        flash("Student updated successfully.", "success")
    except Exception as e:
        flash(f"Error: {e}", "error")
    return redirect(url_for("admin_students"))


@app.route("/admin/students/<int:student_id>/delete", methods=["POST"])
@admin_required
def admin_students_delete(student_id):
    try:
        db.delete_student(student_id)
        flash("Student deleted.", "success")
    except Exception as e:
        flash(f"Cannot delete student: {e}", "error")
    return redirect(url_for("admin_students"))


@app.route("/admin/students/<int:student_id>/history")
@admin_required
def admin_student_history(student_id):
    student = db.get_student_by_id(student_id)
    history = db.get_student_history(student_id)
    return render_template("admin_student_history.html", student=student, history=history)


@app.route("/admin/books")
@admin_required
def admin_books():
    books = db.get_all_books()
    return render_template("admin_books.html", books=books)


@app.route("/admin/books/add", methods=["POST"])
@admin_required
def admin_books_add():
    isbn = request.form.get("isbn", "").strip()
    title = request.form.get("title", "").strip()
    author = request.form.get("author", "").strip()
    publisher = request.form.get("publisher", "").strip()
    year = request.form.get("year_published") or None
    genre = request.form.get("genre", "").strip()
    copies = int(request.form.get("total_copies", 1))
    if title:
        try:
            db.add_book(isbn, title, author, publisher, year, genre, copies)
            flash(f"Book '{title}' added with {copies} copies.", "success")
        except Exception as e:
            flash(f"Error: {e}", "error")
    else:
        flash("Title is required.", "error")
    return redirect(url_for("admin_books"))


@app.route("/admin/books/<int:book_id>/edit", methods=["POST"])
@admin_required
def admin_books_edit(book_id):
    isbn = request.form.get("isbn", "").strip()
    title = request.form.get("title", "").strip()
    author = request.form.get("author", "").strip()
    publisher = request.form.get("publisher", "").strip()
    year = request.form.get("year_published") or None
    genre = request.form.get("genre", "").strip()
    total = int(request.form.get("total_copies", 1))
    try:
        db.update_book(book_id, isbn, title, author, publisher, year, genre, total)
        flash("Book updated successfully.", "success")
    except Exception as e:
        flash(f"Error: {e}", "error")
    return redirect(url_for("admin_books"))


@app.route("/admin/books/<int:book_id>/delete", methods=["POST"])
@admin_required
def admin_books_delete(book_id):
    try:
        db.delete_book(book_id)
        flash("Book removed from catalogue.", "success")
    except Exception as e:
        flash(f"Cannot delete book: {e}", "error")
    return redirect(url_for("admin_books"))


@app.route("/admin/issue-return")
@admin_required
def admin_issue_return():
    db.update_overdue_status()
    students = db.get_all_students()
    books = [b for b in db.get_all_books() if b["available_copies"] > 0]
    active_issues = db.get_active_issues()
    cfg = db.get_fine_config()
    due_preview = (date.today() + timedelta(days=int(cfg["max_borrow_days"]))).strftime("%d %B %Y")
    return render_template(
        "admin_issue_return.html",
        students=students,
        books=books,
        active_issues=active_issues,
        cfg=cfg,
        due_preview=due_preview,
        today=date.today(),
    )


@app.route("/admin/issue", methods=["POST"])
@admin_required
def admin_issue_book():
    student_id = request.form.get("student_id")
    book_id = request.form.get("book_id")
    try:
        db.issue_book(student_id, book_id)
        flash("Book issued successfully.", "success")
    except Exception as e:
        flash(str(e), "error")
    return redirect(url_for("admin_issue_return"))


@app.route("/admin/return/<int:transaction_id>", methods=["POST"])
@admin_required
def admin_return_book(transaction_id):
    try:
        fine = db.return_book(transaction_id)
        if fine > 0:
            flash(f"Book returned. Fine charged: ₹{fine:.2f}", "warning")
        else:
            flash("Book returned on time. No fine.", "success")
    except Exception as e:
        flash(str(e), "error")
    return redirect(url_for("admin_issue_return"))


@app.route("/admin/reports")
@admin_required
def admin_reports():
    db.update_overdue_status()
    transactions = db.get_all_transactions()
    overdue = db.get_overdue_books()
    stats = db.get_stats()
    books = db.get_all_books()

    genre_totals = {}
    for b in books:
        g = b["genre"] or "Uncategorized"
        genre_totals[g] = genre_totals.get(g, 0) + b["total_copies"]
    max_genre = max(genre_totals.values()) if genre_totals else 1

    return render_template(
        "admin_reports.html",
        transactions=transactions,
        overdue=overdue,
        stats=stats,
        genre_totals=genre_totals,
        max_genre=max_genre,
    )


@app.route("/admin/reports/export")
@admin_required
def admin_reports_export():
    transactions = db.get_all_transactions()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Transaction ID", "Roll No", "Student", "Book", "Issued", "Due", "Returned", "Fine", "Status"])
    for t in transactions:
        writer.writerow([
            t["transaction_id"], t["roll_number"], t["full_name"], t["title"],
            t["issued_date"], t["due_date"], t["returned_date"], t["fine_amount"], t["status"]
        ])
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment;filename=transactions.csv"}
    )


# ══════════════════════════════════════════════════════════════════════════════
# STUDENT ROUTES
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/student/dashboard")
@student_required
def student_dashboard():
    db.update_overdue_status()
    sid = session["user_id"]
    student = db.get_student_by_id(sid)
    history = db.get_student_history(sid)
    active = [h for h in history if h["status"] != "returned"]
    overdue = [h for h in history if h["status"] == "overdue"]
    pending_fine = sum(float(h["fine_amount"]) for h in history if h["fine_amount"] and not h["fine_paid"])
    return render_template(
        "student_dashboard.html",
        student=student,
        history=history,
        active=active,
        overdue=overdue,
        pending_fine=pending_fine,
        today=date.today(),
    )


@app.route("/student/browse")
@student_required
def student_browse():
    books = db.get_all_books()
    search = request.args.get("search", "").strip().lower()
    genre_filter = request.args.get("genre", "All")

    genres = sorted(set(b["genre"] for b in books if b["genre"]))
    filtered = books
    if search:
        filtered = [b for b in filtered if search in (b["title"] or "").lower()
                    or search in (b["author"] or "").lower()
                    or search in (b["genre"] or "").lower()]
    if genre_filter != "All":
        filtered = [b for b in filtered if b["genre"] == genre_filter]

    return render_template(
        "student_browse.html",
        books=filtered,
        genres=genres,
        search=search,
        genre_filter=genre_filter,
    )


@app.route("/student/history")
@student_required
def student_history():
    sid = session["user_id"]
    history = db.get_student_history(sid)
    total_fine = sum(float(h["fine_amount"]) for h in history if h["fine_amount"])
    unpaid_fine = sum(float(h["fine_amount"]) for h in history if h["fine_amount"] and not h["fine_paid"])
    return render_template(
        "student_history.html",
        history=history,
        total_fine=total_fine,
        unpaid_fine=unpaid_fine,
    )


@app.route("/student/profile", methods=["GET", "POST"])
@student_required
def student_profile():
    sid = session["user_id"]
    student = db.get_student_by_id(sid)

    if request.method == "POST":
        current = request.form.get("current_password", "")
        new_pw = request.form.get("new_password", "")
        confirm = request.form.get("confirm_password", "")

        verified = db.authenticate_student(student["roll_number"], current)
        if not verified:
            flash("Current password is incorrect.", "error")
        elif new_pw != confirm:
            flash("New passwords do not match.", "error")
        elif len(new_pw) < 4:
            flash("Password must be at least 4 characters.", "error")
        else:
            db.set_student_password(sid, new_pw)
            flash("Password updated successfully.", "success")
        return redirect(url_for("student_profile"))

    return render_template("student_profile.html", student=student)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
