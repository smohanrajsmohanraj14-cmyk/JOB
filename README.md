# NovaTech Solutions - Job Vacancy Website

A simple job vacancy / careers website built with **Python (Flask)** and **SQLite**.

It includes:
- A careers page showing the company and an open job vacancy (NovaTech Solutions - Junior Web Developer)
- **User (candidate) registration & login** — users create an account and log in to apply
- An application form where candidates fill in their details
- Automatic saving of submitted applications to a local SQLite database (`applications.db`)
- A user "My Applications" page to track submitted applications
- **Separate admin login & panel** to view, review, update status, and delete applications

## Project structure

```
job-vacancy-site/
├── app.py                 # Flask app, routes, and database logic
├── applications.db        # SQLite database (created automatically on first run)
├── requirements.txt       # Python dependency
├── README.md
├── static/
│   └── style.css          # Styles
└── templates/
    ├── base.html          # Shared layout
    ├── index.html         # Job vacancy / company page
    ├── register.html      # User registration
    ├── login.html         # User login
    ├── my_applications.html # User's submitted applications
    ├── apply.html         # Application form (user login required)
    ├── success.html       # Submission confirmation
    ├── admin_login.html   # Admin login (separate)
    ├── admin.html         # Admin applications list
    └── admin_detail.html  # Single application detail view
```

## Requirements

- Python 3.8+ (tested with Python 3.15)
- Flask

## Setup & run

1. Open a terminal in the project folder:

   ```powershell
   cd E:\job-vacancy-site
   ```

2. Install the dependency (Flask):

   ```powershell
   pip install -r requirements.txt
   ```

   > If Flask is already installed, you can skip this step.

3. Run the application:

   ```powershell
   python app.py
   ```

4. Open the site in your browser:

   - Careers / vacancy page: http://127.0.0.1:5000/
   - User register: http://127.0.0.1:5000/register
   - User login: http://127.0.0.1:5000/login
   - Application form (requires user login): http://127.0.0.1:5000/apply
   - My applications (user): http://127.0.0.1:5000/my-applications
   - Admin login: http://127.0.0.1:5000/admin/login
   - Admin panel: http://127.0.0.1:5000/admin

## Logins (separate)

### User (candidate) login
- Candidates **register** their own account (name, email, phone, password).
- After logging in, they can fill/submit the application form and view their own applications in **My Applications**.
- User accounts are stored in the `users` table in the database.

### Admin login (separate)
- **Username:** `RAVANAN`
- **Password:** `RAVANAN1519@`
- Admin login is separate from user login and gives access to the admin panel (view/manage all applications).

To use different admin credentials, set environment variables before starting the app:

```powershell
$env:ADMIN_USERNAME="RAVANAN"
$env:ADMIN_PASSWORD="RAVANAN1519@"
$env:SECRET_KEY="a-long-random-secret"
python app.py
```

## How data is saved

- When a candidate submits the form, the details are stored in a SQLite database file named `applications.db` in the project folder.
- The database and tables (`applications`, `users`) are created automatically the first time you run the app.
- Each application is linked to the logged-in user account (`user_id`).
- The admin page reads from this same database and displays all saved applications.

## Notes

- This is a local/demo project. For production use, add proper authentication, CSRF protection, input validation hardening, and deploy behind a production WSGI server.
- The company details and vacancy are defined in `app.py` (the `COMPANY` and `VACANCY` dictionaries) and can be edited easily.
