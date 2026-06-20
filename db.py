import mysql.connector
from mysql.connector import Error
import hashlib
import os
from datetime import date, timedelta

DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "port": int(os.environ.get("DB_PORT", 3306)),
    "user": os.environ.get("DB_USER", "root"),
    "password": os.environ.get("DB_PASSWORD", ""),
    "database": os.environ.get("DB_NAME", "library_db"),
    "autocommit": False,
}

# Aiven (and most cloud MySQL hosts) require SSL. Set DB_SSL=true in your
# environment when connecting to a cloud database; leave unset for local MySQL.
if os.environ.get("DB_SSL", "false").lower() == "true":
    DB_CONFIG["ssl_disabled"] = False
    DB_CONFIG["ssl_verify_identity"] = False

def get_connection():
    return mysql.connector.connect(**DB_CONFIG)

def run_query(query, params=None, fetch=True):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(query, params or ())
        if fetch:
            result = cursor.fetchall()
        else:
            conn.commit()
            result = cursor.rowcount
        return result
    except Error as e:
        conn.rollback()
        raise e
    finally:
        cursor.close()
        conn.close()

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# ── AUTH ─────────────────────────────────────────────────────────────────────
def authenticate_admin(username, password):
    rows = run_query(
        "SELECT * FROM admins WHERE username=%s AND password_hash=%s",
        (username, hash_password(password))
    )
    return rows[0] if rows else None

def authenticate_student(roll_number, password):
    rows = run_query(
        "SELECT * FROM students WHERE roll_number=%s AND password_hash=%s AND is_active=1",
        (roll_number, hash_password(password))
    )
    return rows[0] if rows else None

def set_student_password(student_id, new_password):
    run_query(
        "UPDATE students SET password_hash=%s WHERE student_id=%s",
        (hash_password(new_password), student_id), fetch=False
    )

# ── FINE CONFIG ───────────────────────────────────────────────────────────────
def get_fine_config():
    rows = run_query("SELECT * FROM fine_config LIMIT 1")
    return rows[0] if rows else {"fine_per_day": 2.00, "max_borrow_days": 14}

def calculate_fine(due_date, returned_date=None):
    cfg = get_fine_config()
    check_date = returned_date or date.today()
    if isinstance(due_date, str):
        due_date = date.fromisoformat(due_date)
    overdue_days = (check_date - due_date).days
    return round(overdue_days * float(cfg["fine_per_day"]), 2) if overdue_days > 0 else 0.0

# ── STUDENTS ──────────────────────────────────────────────────────────────────
def get_all_students():
    return run_query("SELECT * FROM students ORDER BY full_name")

def get_student_by_id(student_id):
    rows = run_query("SELECT * FROM students WHERE student_id=%s", (student_id,))
    return rows[0] if rows else None

def add_student(roll_number, full_name, email, phone, department, year_of_study, password):
    run_query(
        "INSERT INTO students (roll_number, full_name, email, phone, department, year_of_study, password_hash) VALUES (%s,%s,%s,%s,%s,%s,%s)",
        (roll_number, full_name, email, phone, department, year_of_study, hash_password(password)),
        fetch=False
    )

def update_student(student_id, roll_number, full_name, email, phone, department, year_of_study, is_active):
    run_query(
        "UPDATE students SET roll_number=%s, full_name=%s, email=%s, phone=%s, department=%s, year_of_study=%s, is_active=%s WHERE student_id=%s",
        (roll_number, full_name, email, phone, department, year_of_study, is_active, student_id), fetch=False
    )

def delete_student(student_id):
    run_query("DELETE FROM students WHERE student_id=%s", (student_id,), fetch=False)

def get_student_history(student_id):
    return run_query("""
        SELECT t.transaction_id, b.title, b.author, t.issued_date, t.due_date,
               t.returned_date, t.fine_amount, t.fine_paid, t.status
        FROM transactions t JOIN books b ON t.book_id = b.book_id
        WHERE t.student_id = %s ORDER BY t.issued_date DESC
    """, (student_id,))

# ── BOOKS ─────────────────────────────────────────────────────────────────────
def get_all_books():
    return run_query("SELECT * FROM books ORDER BY title")

def add_book(isbn, title, author, publisher, year_published, genre, copies):
    run_query(
        "INSERT INTO books (isbn, title, author, publisher, year_published, genre, total_copies, available_copies) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
        (isbn, title, author, publisher, year_published, genre, copies, copies), fetch=False
    )

def update_book(book_id, isbn, title, author, publisher, year_published, genre, total_copies):
    run_query(
        "UPDATE books SET isbn=%s, title=%s, author=%s, publisher=%s, year_published=%s, genre=%s, total_copies=%s WHERE book_id=%s",
        (isbn, title, author, publisher, year_published, genre, total_copies, book_id), fetch=False
    )

def delete_book(book_id):
    run_query("DELETE FROM books WHERE book_id=%s", (book_id,), fetch=False)

# ── TRANSACTIONS ──────────────────────────────────────────────────────────────
def issue_book(student_id, book_id):
    cfg = get_fine_config()
    issued_date = date.today()
    due_date = issued_date + timedelta(days=int(cfg["max_borrow_days"]))
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT available_copies FROM books WHERE book_id=%s FOR UPDATE", (book_id,))
        book = cursor.fetchone()
        if not book or book["available_copies"] < 1:
            raise ValueError("No copies available.")
        cursor.execute(
            "INSERT INTO transactions (student_id, book_id, issued_date, due_date, status) VALUES (%s,%s,%s,%s,'issued')",
            (student_id, book_id, issued_date, due_date)
        )
        cursor.execute("UPDATE books SET available_copies = available_copies - 1 WHERE book_id=%s", (book_id,))
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cursor.close()
        conn.close()

def return_book(transaction_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM transactions WHERE transaction_id=%s FOR UPDATE", (transaction_id,))
        txn = cursor.fetchone()
        if not txn:
            raise ValueError("Transaction not found.")
        if txn["status"] == "returned":
            raise ValueError("Book already returned.")
        returned_date = date.today()
        fine = calculate_fine(txn["due_date"], returned_date)
        cursor.execute(
            "UPDATE transactions SET returned_date=%s, fine_amount=%s, status='returned' WHERE transaction_id=%s",
            (returned_date, fine, transaction_id)
        )
        cursor.execute("UPDATE books SET available_copies = available_copies + 1 WHERE book_id=%s", (txn["book_id"],))
        conn.commit()
        return fine
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cursor.close()
        conn.close()

def get_active_issues():
    return run_query("""
        SELECT t.transaction_id, s.roll_number, s.full_name, b.title, b.author,
               t.issued_date, t.due_date, t.status,
               DATEDIFF(CURDATE(), t.due_date) AS overdue_days
        FROM transactions t
        JOIN students s ON t.student_id = s.student_id
        JOIN books b ON t.book_id = b.book_id
        WHERE t.status != 'returned' ORDER BY t.due_date ASC
    """)

def update_overdue_status():
    run_query(
        "UPDATE transactions SET status='overdue' WHERE due_date < CURDATE() AND status='issued'",
        fetch=False
    )

# ── REPORTS ───────────────────────────────────────────────────────────────────
def get_all_transactions():
    return run_query("""
        SELECT t.transaction_id, s.roll_number, s.full_name, b.title,
               t.issued_date, t.due_date, t.returned_date,
               t.fine_amount, t.fine_paid, t.status
        FROM transactions t
        JOIN students s ON t.student_id = s.student_id
        JOIN books b ON t.book_id = b.book_id
        ORDER BY t.issued_date DESC
    """)

def get_overdue_books():
    return run_query("""
        SELECT t.transaction_id, s.roll_number, s.full_name, s.phone, b.title,
               t.due_date, DATEDIFF(CURDATE(), t.due_date) AS overdue_days,
               DATEDIFF(CURDATE(), t.due_date) * fc.fine_per_day AS current_fine
        FROM transactions t
        JOIN students s ON t.student_id = s.student_id
        JOIN books b ON t.book_id = b.book_id
        CROSS JOIN fine_config fc
        WHERE t.status = 'overdue' ORDER BY overdue_days DESC
    """)

def get_stats():
    stats = {}
    stats["active_students"] = run_query("SELECT COUNT(*) AS c FROM students WHERE is_active=1")[0]["c"]
    row = run_query("SELECT COUNT(*) AS c, SUM(total_copies) AS t, SUM(available_copies) AS a FROM books")[0]
    stats["total_books"] = row["c"]
    stats["total_copies"] = row["t"] or 0
    stats["available_copies"] = row["a"] or 0
    stats["active_issues"] = run_query("SELECT COUNT(*) AS c FROM transactions WHERE status != 'returned'")[0]["c"]
    stats["overdue_count"] = run_query("SELECT COUNT(*) AS c FROM transactions WHERE status = 'overdue'")[0]["c"]
    stats["pending_fines"] = run_query("SELECT COALESCE(SUM(fine_amount),0) AS c FROM transactions WHERE fine_paid=0 AND fine_amount>0")[0]["c"]
    return stats
