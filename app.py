import os
import sqlite3
from datetime import datetime
from functools import wraps

from flask import (
    Flask,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "applications.db")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-secret-key")
# Admin credentials (can be overridden with environment variables)
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "RAVANAN")
_admin_pw = os.environ.get("ADMIN_PASSWORD", "RAVANAN1519@")
ADMIN_PASSWORD_HASH = generate_password_hash(_admin_pw)

# Company and vacancy details (selected company)
COMPANY = {
    "name": "NovaTech Solutions",
    "tagline": "Building smarter digital products",
    "location": "Bengaluru, Karnataka, India",
    "email": "careers@novatechsolutions.example",
    "phone": "+91 80 4567 8900",
    "website": "www.novatechsolutions.example",
    "about": (
        "NovaTech Solutions is a growing software company focused on web, mobile, "
        "and cloud products for businesses across India and beyond."
    ),
}

VACANCY = {
    "id": "NT-2026-014",
    "title": "Junior Web Developer",
    "department": "Engineering",
    "type": "Full-time",
    "location": "Bengaluru, Karnataka (On-site)",
    "experience": "0 - 2 years",
    "salary": "INR 3,00,000 - 5,00,000 per annum",
    "openings": 3,
    "deadline": "30 June 2026",
    "description": (
        "We are looking for a motivated Junior Web Developer to join our Engineering "
        "team. You will work with senior developers to build and maintain web "
        "applications for our clients."
    ),
    "responsibilities": [
        "Develop and maintain responsive web pages and features.",
        "Collaborate with designers and backend developers.",
        "Write clean, readable, and well-documented code.",
        "Test and debug applications before release.",
        "Learn new tools and technologies as needed.",
    ],
    "requirements": [
        "Bachelor's degree in Computer Science, IT, or a related field (or equivalent).",
        "Basic knowledge of HTML, CSS, JavaScript, and Python.",
        "Familiarity with databases and version control (Git) is a plus.",
        "Good communication and problem-solving skills.",
        "Willingness to learn and work in a team.",
    ],
}


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DB_PATH)
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            application_id TEXT UNIQUE NOT NULL,
            submitted_at TEXT NOT NULL,
            company_name TEXT NOT NULL,
            job_id TEXT NOT NULL,
            job_title TEXT NOT NULL,
            full_name TEXT NOT NULL,
            father_name TEXT,
            dob TEXT,
            gender TEXT,
            email TEXT NOT NULL,
            phone TEXT NOT NULL,
            address TEXT,
            city TEXT,
            state TEXT,
            pincode TEXT,
            education TEXT,
            qualification TEXT,
            passing_year TEXT,
            percentage TEXT,
            experience_years TEXT,
            current_company TEXT,
            current_role TEXT,
            skills TEXT,
            expected_salary TEXT,
            notice_period TEXT,
            preferred_start_date TEXT,
            linkedin TEXT,
            portfolio TEXT,
            cover_letter TEXT,
            declaration INTEGER NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'New',
            user_id INTEGER
        )
        """
    )
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    # Migration: add user_id column to applications if missing (existing DBs)
    cols = [r[1] for r in db.execute("PRAGMA table_info(applications)").fetchall()]
    if "user_id" not in cols:
        db.execute("ALTER TABLE applications ADD COLUMN user_id INTEGER")
    db.commit()
    db.close()


def generate_application_id():
    # Format: NT-APP-YYYYMMDD-HHMMSSMM (includes microseconds fragment for uniqueness)
    now = datetime.now()
    return f"NT-APP-{now.strftime('%Y%m%d-%H%M%S')}-{now.strftime('%f')[:3]}"


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin_logged_in"):
            flash("Please log in as admin to access this page.", "error")
            return redirect(url_for("admin_login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def user_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to continue.", "error")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    db = get_db()
    return db.execute("SELECT id, name, email, phone, created_at FROM users WHERE id = ?", (uid,)).fetchone()


@app.context_processor
def inject_auth():
    return {
        "current_user": current_user(),
        "admin_logged_in": bool(session.get("admin_logged_in")),
    }


@app.route("/")
def index():
    return render_template("index.html", company=COMPANY, vacancy=VACANCY)


@app.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        return redirect(url_for("my_applications"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        errors = []
        if not name:
            errors.append("Full name is required.")
        if not email or "@" not in email or "." not in email.split("@")[-1]:
            errors.append("A valid email address is required.")
        phone_digits = "".join(ch for ch in phone if ch.isdigit())
        if phone and len(phone_digits) < 10:
            errors.append("Please enter a valid phone number (at least 10 digits).")
        if len(password) < 6:
            errors.append("Password must be at least 6 characters long.")
        if password != confirm:
            errors.append("Passwords do not match.")

        if not errors:
            db = get_db()
            existing = db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
            if existing:
                errors.append("An account with this email already exists. Please log in.")

        if errors:
            for err in errors:
                flash(err, "error")
            return render_template(
                "register.html",
                company=COMPANY,
                form={"name": name, "email": email, "phone": phone},
            )

        db = get_db()
        db.execute(
            "INSERT INTO users (name, email, phone, password_hash, created_at) VALUES (?, ?, ?, ?, ?)",
            (
                name,
                email,
                phone,
                generate_password_hash(password),
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            ),
        )
        db.commit()
        user = db.execute("SELECT id, name FROM users WHERE email = ?", (email,)).fetchone()
        # Keep admin session separate; only set user session keys.
        session["user_id"] = user["id"]
        session["user_name"] = user["name"]
        flash("Account created successfully. Welcome!", "success")
        next_url = request.args.get("next") or url_for("apply")
        return redirect(next_url)

    return render_template("register.html", company=COMPANY, form={})


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("my_applications"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Invalid email or password.", "error")
            return render_template("login.html", company=COMPANY, form={"email": email})

        # Keep admin session separate; only set user session keys.
        session["user_id"] = user["id"]
        session["user_name"] = user["name"]
        flash("Logged in successfully.", "success")
        next_url = request.args.get("next") or url_for("my_applications")
        return redirect(next_url)

    return render_template("login.html", company=COMPANY, form={})


@app.route("/logout")
def logout():
    session.pop("user_id", None)
    session.pop("user_name", None)
    flash("You have been logged out.", "success")
    return redirect(url_for("index"))


@app.route("/my-applications")
@user_required
def my_applications():
    db = get_db()
    user = current_user()
    applications = db.execute(
        """
        SELECT * FROM applications
        WHERE user_id = ?
        ORDER BY datetime(submitted_at) DESC, id DESC
        """,
        (session["user_id"],),
    ).fetchall()
    return render_template(
        "my_applications.html",
        company=COMPANY,
        vacancy=VACANCY,
        user=user,
        applications=applications,
    )


@app.route("/apply", methods=["GET", "POST"])
@user_required
def apply():
    user = current_user()
    if request.method == "POST":
        form = request.form

        required_fields = {
            "full_name": "Full name",
            "email": "Email address",
            "phone": "Phone number",
            "dob": "Date of birth",
            "gender": "Gender",
            "address": "Address",
            "city": "City",
            "state": "State",
            "pincode": "Pincode",
            "education": "Highest education",
            "qualification": "Qualification / degree",
            "passing_year": "Year of passing",
            "experience_years": "Total experience",
            "skills": "Skills",
            "preferred_start_date": "Preferred start date",
            "cover_letter": "Cover letter",
        }

        errors = []
        cleaned = {}
        for field, label in required_fields.items():
            value = form.get(field, "").strip()
            cleaned[field] = value
            if not value:
                errors.append(f"{label} is required.")

        if not form.get("declaration"):
            errors.append("You must confirm the declaration before submitting.")

        # Basic email/phone sanity checks
        email = cleaned.get("email", "")
        if email and ("@" not in email or "." not in email.split("@")[-1]):
            errors.append("Please enter a valid email address.")

        phone = cleaned.get("phone", "")
        phone_digits = "".join(ch for ch in phone if ch.isdigit())
        if phone and len(phone_digits) < 10:
            errors.append("Please enter a valid phone number (at least 10 digits).")

        if errors:
            for err in errors:
                flash(err, "error")
            return render_template(
                "apply.html",
                company=COMPANY,
                vacancy=VACANCY,
                form=form,
                user=user,
            )

        application_id = generate_application_id()
        submitted_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        db = get_db()
        values = (
            application_id,
            submitted_at,
            COMPANY["name"],
            VACANCY["id"],
            VACANCY["title"],
            form.get("full_name", "").strip(),
            form.get("father_name", "").strip(),
            form.get("dob", "").strip(),
            form.get("gender", "").strip(),
            form.get("email", "").strip(),
            form.get("phone", "").strip(),
            form.get("address", "").strip(),
            form.get("city", "").strip(),
            form.get("state", "").strip(),
            form.get("pincode", "").strip(),
            form.get("education", "").strip(),
            form.get("qualification", "").strip(),
            form.get("passing_year", "").strip(),
            form.get("percentage", "").strip(),
            form.get("experience_years", "").strip(),
            form.get("current_company", "").strip(),
            form.get("current_role", "").strip(),
            form.get("skills", "").strip(),
            form.get("expected_salary", "").strip(),
            form.get("notice_period", "").strip(),
            form.get("preferred_start_date", "").strip(),
            form.get("linkedin", "").strip(),
            form.get("portfolio", "").strip(),
            form.get("cover_letter", "").strip(),
            1 if form.get("declaration") else 0,
            "New",
            session["user_id"],
        )
        insert_sql = """
                INSERT INTO applications (
                    application_id, submitted_at, company_name, job_id, job_title,
                    full_name, father_name, dob, gender, email, phone,
                    address, city, state, pincode,
                    education, qualification, passing_year, percentage,
                    experience_years, current_company, current_role, skills,
                    expected_salary, notice_period, preferred_start_date,
                    linkedin, portfolio, cover_letter, declaration, status, user_id
                ) VALUES (
                    ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?,
                    ?, ?, ?, ?,
                    ?, ?, ?, ?,
                    ?, ?, ?,
                    ?, ?, ?, ?, ?, ?
                )
                """
        try:
            db.execute(insert_sql, values)
            db.commit()
        except sqlite3.IntegrityError:
            # Extremely unlikely collision; regenerate once.
            values = (generate_application_id(),) + values[1:]
            db.execute(insert_sql, values)
            db.commit()
            application_id = values[0]

        return redirect(url_for("success", application_id=application_id))

    # Prefill from user account
    form = {
        "full_name": user["name"] or "",
        "email": user["email"] or "",
        "phone": user["phone"] or "",
    }
    return render_template("apply.html", company=COMPANY, vacancy=VACANCY, form=form, user=user)


@app.route("/success")
@user_required
def success():
    application_id = request.args.get("application_id", "")
    db = get_db()
    application = None
    if application_id:
        application = db.execute(
            "SELECT * FROM applications WHERE application_id = ? AND user_id = ?",
            (application_id, session["user_id"]),
        ).fetchone()
    return render_template(
        "success.html",
        company=COMPANY,
        vacancy=VACANCY,
        application=application,
        application_id=application_id,
    )


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if session.get("admin_logged_in"):
        return redirect(url_for("admin"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if username == ADMIN_USERNAME and check_password_hash(ADMIN_PASSWORD_HASH, password):
            session["admin_logged_in"] = True
            session["admin_username"] = username
            flash("Admin login successful.", "success")
            next_url = request.args.get("next") or url_for("admin")
            return redirect(next_url)
        flash("Incorrect admin username or password.", "error")

    return render_template("admin_login.html", company=COMPANY)


@app.route("/admin/logout")
def admin_logout():
    session.pop("admin_logged_in", None)
    session.pop("admin_username", None)
    flash("Admin logged out.", "success")
    return redirect(url_for("admin_login"))


@app.route("/admin")
@admin_required
def admin():
    db = get_db()
    applications = db.execute(
        "SELECT * FROM applications ORDER BY datetime(submitted_at) DESC, id DESC"
    ).fetchall()
    users = db.execute(
        "SELECT * FROM users ORDER BY datetime(created_at) DESC, id DESC"
    ).fetchall()

    total = len(applications)
    today = datetime.now().strftime("%Y-%m-%d")
    today_count = sum(1 for a in applications if str(a["submitted_at"]).startswith(today))

    return render_template(
        "admin.html",
        company=COMPANY,
        vacancy=VACANCY,
        applications=applications,
        users=users,
        total=total,
        today_count=today_count,
        total_users=len(users),
    )


@app.route("/admin/application/<int:app_id>")
@admin_required
def admin_application_detail(app_id):
    db = get_db()
    application = db.execute(
        "SELECT * FROM applications WHERE id = ?", (app_id,)
    ).fetchone()
    if application is None:
        flash("Application not found.", "error")
        return redirect(url_for("admin"))
    return render_template(
        "admin_detail.html",
        company=COMPANY,
        application=application,
    )


@app.route("/admin/application/<int:app_id>/status", methods=["POST"])
@admin_required
def admin_update_status(app_id):
    status = request.form.get("status", "New").strip()
    allowed = {"New", "Reviewed", "Shortlisted", "Rejected", "Hired"}
    if status not in allowed:
        status = "New"
    db = get_db()
    db.execute("UPDATE applications SET status = ? WHERE id = ?", (status, app_id))
    db.commit()
    flash("Application status updated.", "success")
    return redirect(url_for("admin_application_detail", app_id=app_id))


@app.route("/admin/application/<int:app_id>/delete", methods=["POST"])
@admin_required
def admin_delete_application(app_id):
    db = get_db()
    db.execute("DELETE FROM applications WHERE id = ?", (app_id,))
    db.commit()
    flash("Application deleted.", "success")
    return redirect(url_for("admin"))


if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 5000))
    print(f"Starting {COMPANY['name']} Careers site on http://127.0.0.1:{port}")
    print(f"User login:  http://127.0.0.1:{port}/login")
    print(f"Admin login: http://127.0.0.1:{port}/admin/login  (username: {ADMIN_USERNAME})")
    app.run(host="127.0.0.1", port=port, debug=True)
