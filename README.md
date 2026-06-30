# User Management System — Flask + MySQL

A 2-tier app: Flask handles routing/logic and auth, MySQL stores the data.
Register, log in, view all users, view/edit a single profile, and change
your password.

## Project structure

```
flask-user-management/
├── app.py                  # Flask routes (the application tier)
├── schema.sql               # Database + table creation (the data tier)
├── requirements.txt
├── static/style.css
└── templates/
    ├── base.html             # layout: includes header + menus + flash messages
    ├── header.html           # masthead/logo, shown on every page
    ├── menus.html            # nav bar (Users / Change Password / Logout) — only shown when logged in
    ├── login.html
    ├── register.html         # also used as "add user", since any logged-in user can add others
    ├── users.html            # list of all users (the landing page after login)
    ├── view.html             # view a single user's full detail
    ├── edit.html             # edit a user
    └── password_change.html  # change your own password
```

## 1. Set up MySQL

```bash
mysql -u root -p < schema.sql
```

This creates a `user_management` database with a `users` table. There's no
seed data this time — passwords have to go through the app's hashing, so
create your first account via the **Register** page once the app is running.

## 2. Configure the app

Open `app.py` and update `DB_CONFIG` near the top with your MySQL
username/password:

```python
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "your_mysql_password",
    "database": "user_management",
}
```

Also change `app.secret_key` to a random string — it signs the session
cookie, so don't ship the placeholder value.

## 3. Install dependencies

```bash
python3 -m venv venv
source venv/bin/activate        # on Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## 4. Run it

```bash
python app.py
```

Visit **http://127.0.0.1:5000** — you'll land on the login page. Click
**Register here** to create your first account, then sign in.

## How the pieces fit together

- **Passwords are hashed**, never stored in plain text. `generate_password_hash()`
  on registration/password-change, `check_password_hash()` on login.
- **`session`** holds `user_id` and `user_name` after login. The
  `@login_required` decorator checks for `user_id` and bounces to `/login`
  if it's missing — applied to every route except `/login` and `/register`.
- **Any logged-in user can view, edit, or delete any other user** (you chose
  the no-roles option) — there's no ownership check on those routes. If you
  later want users to only manage their own profile, that's the line to add:
  compare `session['user_id']` against the record's `id` before allowing the
  edit/delete.
- **Parameterized queries** (`%s` placeholders) are used everywhere instead of
  string-formatting values into SQL — this is what prevents SQL injection.
- **Error 1062** is MySQL's "duplicate entry" code, caught specifically so a
  repeated email shows a friendly message instead of a stack trace.

## Things to try next, in order of difficulty

1. **Self-only permissions** — restrict edit/delete to your own account
   (the option you didn't pick this time) using the `session['user_id']`
   check mentioned above.
2. **Search/filter** on the users list (`WHERE name LIKE %s`).
3. **"Remember me"** — extend session lifetime with `session.permanent = True`
   and `PERMANENT_SESSION_LIFETIME`.
4. **Flask-WTF** — replace the hand-rolled forms with `FlaskForm` for
   built-in CSRF protection and validation.
5. **Role-based access** — add an `is_admin` column and gate certain routes
   to admins only.
6. **Dockerize it** — a `Dockerfile` for Flask plus a `docker-compose.yml`
   that also spins up MySQL. Given your Docker background this should feel
   familiar, and sets you up to deploy to your Azure VM.

## Common gotchas

- **`Access denied for user 'root'@'localhost'`** — your `DB_CONFIG`
  password doesn't match what MySQL has.
- **`Can't connect to MySQL server`** — MySQL isn't running.
  Linux: `sudo systemctl start mysql`. Mac (Homebrew): `brew services start mysql`.
- **`ModuleNotFoundError: No module named 'mysql'`** — you're not inside the
  virtual environment, or `pip install` ran before activating it.
- **Logged in but immediately bounced back to login** — usually means
  `app.secret_key` changed between requests (e.g. you restarted the app
  with `debug=True` and it re-ran with a different key, if you'd made it
  dynamic). Keep it a fixed string.
