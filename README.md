# ScholarHub – Digital Scholarship Application System

A reconstructed Flask project based on the supplied IT22711 Distributed and Cloud Computing Laboratory PDF. It implements the main workflows described in the report: student registration/login, profile management, scholarship listings, eligibility checks, applications, document uploads, admin review and status updates.

> **Important:** The supplied PDF is a lab report containing selected code excerpts and screenshots, not the complete original source repository. This ZIP is a clean, reconstructed implementation based on that material. It may differ from the exact application shown in the report.

## Technology
- Python and Flask
- Flask-SQLAlchemy with SQLite by default
- Flask-Login authentication
- Werkzeug password hashing and secure filenames
- HTML/CSS templates
- Gunicorn deployment entry point

## Run locally

1. Install Python 3.10 or newer.
2. Extract this ZIP and open a terminal in the project folder.
3. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # macOS/Linux:
   source .venv/bin/activate
   ```

4. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

5. Set environment variables. Copy `.env.example` to `.env` and change the secret and admin password. The app reads `.env` when launched through a dotenv-enabled environment only if you add `load_dotenv`; alternatively export the variables in your terminal. For convenience, set `SECRET_KEY` and `ADMIN_PASSWORD` in your shell.

6. Initialize the database and sample scholarships:

   ```bash
   flask --app app init-db
   ```

7. Run the app:

   ```bash
   flask --app app run --debug
   ```

   Open http://127.0.0.1:5000

## Default admin username
The database initialization command creates an administrator named `admin`. Set `ADMIN_PASSWORD` before running `flask --app app init-db`. If you do not set it, the development fallback password is `change-admin-password`. Change it before any real use.

## Main routes
- `/` – Home page
- `/register` and `/login` – Student account access
- `/student` – Student dashboard
- `/profile` – Student profile
- `/scholarships` – Scholarship list
- `/eligibility` – Eligibility checker
- `/apply/<id>` – Scholarship application
- `/admin` – Administrator dashboard
- `/admin/application/<id>` – Review and update an application

## GitHub upload
Create a new GitHub repository, extract this ZIP, then upload the project files (or use `git init`, `git add .`, `git commit`, and `git push`). Do not commit `.env`, real student documents, uploaded files, or a production database.

## Before production use
This is an educational starter implementation. Add CSRF protection, stronger validation, authorization checks for uploaded document access, email notification configuration, database migrations, secure production configuration, and tests before deployment. The PDF mentions AWS Elastic Beanstalk and Gunicorn; the included `Procfile` provides a Gunicorn entry point, but AWS deployment is not performed by this ZIP.
