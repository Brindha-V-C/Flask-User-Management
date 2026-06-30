from functools import wraps
import os
import time

from flask import Flask, render_template, request, redirect, url_for, flash, session
import mysql.connector
from mysql.connector import Error
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-locally") # needed for sessions + flash messages

# ---------------------------------------------------------------------------
# Database configuration — edit these to match your local MySQL setup
# ---------------------------------------------------------------------------

DB_CONFIG = {
    "host":     os.environ.get("DB_HOST", "localhost"),
    "user":     os.environ.get("DB_USER", "root"),
    "password": os.environ.get("DB_PASSWORD", "default_password"),
    "database": os.environ.get("DB_NAME", "user_management"),
}


def get_db_connection():
    retries = 5
    while retries:
        try:
            return mysql.connector.connect(**DB_CONFIG)
        except Error:
            retries -= 1
            print(f"DB not ready, retrying... ({retries} attempts left)")
            time.sleep(3)
    raise Exception("Could not connect to MySQL after several retries")


def login_required(view):
    """Redirect to /login if there's no active session."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "error")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


# ---------------------------------------------------------------------------
# Auth routes
# ---------------------------------------------------------------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()

        if not name or not email or not password:
            flash("Name, email, and password are required.", "error")
            return redirect(url_for("register"))
        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return redirect(url_for("register"))
        if len(password) < 6:
            flash("Password must be at least 6 characters.", "error")
            return redirect(url_for("register"))

        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO users (name, email, password, phone, address) "
                "VALUES (%s, %s, %s, %s, %s)",
                (name, email, generate_password_hash(password), phone, address),
            )
            conn.commit()
            flash("Account created. Please log in.", "success")
            return redirect(url_for("login"))
        except Error as e:
            conn.rollback()
            if e.errno == 1062:
                flash("That email is already registered.", "error")
            else:
                flash(f"Database error: {e}", "error")
            return redirect(url_for("register"))
        finally:
            cursor.close()
            conn.close()

    return render_template("register.html", page_title="Create Account")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            flash(f"Welcome back, {user['name']}.", "success")
            return redirect(url_for("users"))

        flash("Invalid email or password.", "error")
        return redirect(url_for("login"))

    return render_template("login.html", page_title="Sign In")


@app.route("/logout")
def logout():
    session.clear()
    flash("You've been logged out.", "success")
    return redirect(url_for("login"))


# ---------------------------------------------------------------------------
# User management routes (all require login)
# ---------------------------------------------------------------------------
@app.route("/")
@app.route("/users")
@login_required
def users():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT id, name, email, phone, address, created_at FROM users ORDER BY id DESC"
    )
    all_users = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template("users.html", users=all_users, page_title="User Management")


@app.route("/view/<int:user_id>")
@login_required
def view_user(user_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT id, name, email, phone, address, created_at FROM users WHERE id = %s",
        (user_id,),
    )
    user = cursor.fetchone()
    cursor.close()
    conn.close()

    if user is None:
        flash("User not found.", "error")
        return redirect(url_for("users"))

    return render_template("view.html", user=user, page_title="User Detail")


@app.route("/edit/<int:user_id>", methods=["GET", "POST"])
@login_required
def edit_user(user_id):
    conn = get_db_connection()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()

        if not name or not email:
            flash("Name and email are required.", "error")
            conn.close()
            return redirect(url_for("edit_user", user_id=user_id))

        cursor = conn.cursor()
        try:
            cursor.execute(
                "UPDATE users SET name=%s, email=%s, phone=%s, address=%s WHERE id=%s",
                (name, email, phone, address, user_id),
            )
            conn.commit()
            flash("User updated.", "success")
            # keep the navbar's "signed in as" name correct if you edited yourself
            if session.get("user_id") == user_id:
                session["user_name"] = name
        except Error as e:
            conn.rollback()
            if e.errno == 1062:
                flash("That email is already registered.", "error")
            else:
                flash(f"Database error: {e}", "error")
        finally:
            cursor.close()
            conn.close()
        return redirect(url_for("view_user", user_id=user_id))

    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()

    if user is None:
        flash("User not found.", "error")
        return redirect(url_for("users"))

    return render_template("edit.html", user=user, page_title="Edit User")


@app.route("/delete/<int:user_id>", methods=["POST"])
@login_required
def delete_user(user_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM users WHERE id = %s", (user_id,))
        conn.commit()
        flash("User deleted.", "success")
    except Error as e:
        conn.rollback()
        flash(f"Database error: {e}", "error")
    finally:
        cursor.close()
        conn.close()

    # if you deleted your own account, you can't stay logged in
    if session.get("user_id") == user_id:
        session.clear()
        return redirect(url_for("login"))

    return redirect(url_for("users"))


@app.route("/password_change", methods=["GET", "POST"])
@login_required
def password_change():
    if request.method == "POST":
        current_password = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE id = %s", (session["user_id"],))
        user = cursor.fetchone()
        cursor.close()

        if not user or not check_password_hash(user["password"], current_password):
            conn.close()
            flash("Current password is incorrect.", "error")
            return redirect(url_for("password_change"))
        if new_password != confirm_password:
            conn.close()
            flash("New passwords do not match.", "error")
            return redirect(url_for("password_change"))
        if len(new_password) < 6:
            conn.close()
            flash("New password must be at least 6 characters.", "error")
            return redirect(url_for("password_change"))

        update_cursor = conn.cursor()
        try:
            update_cursor.execute(
                "UPDATE users SET password=%s WHERE id=%s",
                (generate_password_hash(new_password), session["user_id"]),
            )
            conn.commit()
            flash("Password changed successfully.", "success")
        except Error as e:
            conn.rollback()
            flash(f"Database error: {e}", "error")
        finally:
            update_cursor.close()
            conn.close()
        return redirect(url_for("users"))

    return render_template("password_change.html", page_title="Change Password")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
