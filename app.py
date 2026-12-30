import os
from datetime import date
from flask import Flask, render_template, redirect, url_for, flash, request, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "login"

ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg"}

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="student", nullable=False)
    profile = db.relationship("StudentProfile", backref="user", uselist=False)
    applications = db.relationship("Application", backref="applicant", lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class StudentProfile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), unique=True, nullable=False)
    full_name = db.Column(db.String(120), nullable=False, default="")
    percentage = db.Column(db.Float)
    annual_income = db.Column(db.Float)
    category = db.Column(db.String(80))
    course = db.Column(db.String(150))
    institution = db.Column(db.String(180))
    year_of_study = db.Column(db.Integer)

class Scholarship(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    scholarship_type = db.Column(db.String(100), nullable=False)
    amount = db.Column(db.Float, default=0)
    deadline = db.Column(db.Date)
    minimum_percentage = db.Column(db.Float, default=0)
    maximum_income = db.Column(db.Float)
    eligible_category = db.Column(db.String(100))
    eligible_course = db.Column(db.String(150))
    required_documents = db.Column(db.Text, nullable=False, default="Income Certificate\\nID Proof\\nBonafide Certificate\\nMarksheet")
    active = db.Column(db.Boolean, default=True)

class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    scholarship_id = db.Column(db.Integer, db.ForeignKey("scholarship.id"), nullable=False)
    amount_requested = db.Column(db.Float, nullable=False)
    reason = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(30), default="Pending")
    remarks = db.Column(db.Text, default="")
    submitted_on = db.Column(db.Date, default=date.today)
    scholarship = db.relationship("Scholarship")
    documents = db.relationship("ApplicationDocument", backref="application", cascade="all, delete-orphan")

class ApplicationDocument(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(db.Integer, db.ForeignKey("application.id"), nullable=False)
    document_type = db.Column(db.String(100), nullable=False)
    filename = db.Column(db.String(255), nullable=False)

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

def eligibility_result(profile, scholarship):
    reasons = []
    if not profile:
        return False, ["Complete your student profile first."]
    if profile.percentage is None:
        reasons.append("Academic percentage is missing.")
    elif profile.percentage < (scholarship.minimum_percentage or 0):
        reasons.append(f"Minimum percentage required: {scholarship.minimum_percentage}%.")
    if scholarship.maximum_income is not None:
        if profile.annual_income is None:
            reasons.append("Annual family income is missing.")
        elif profile.annual_income > scholarship.maximum_income:
            reasons.append(f"Maximum annual income: ₹{scholarship.maximum_income:,.0f}.")
    if scholarship.eligible_category:
        allowed = [x.strip().lower() for x in scholarship.eligible_category.split("/")]
        if (profile.category or "").lower() not in allowed:
            reasons.append("Your category does not match this scholarship.")
    if scholarship.eligible_course and scholarship.eligible_course.lower() not in (profile.course or "").lower():
        reasons.append("Your course does not match the scholarship course rule.")
    if scholarship.deadline and date.today() > scholarship.deadline:
        reasons.append("Application deadline has passed.")
    return len(reasons) == 0, reasons

def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-this-development-key")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL", "sqlite:///scholarship.db")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024
    app.config["UPLOAD_FOLDER"] = os.path.join(app.root_path, "uploads")

    db.init_app(app)
    login_manager.init_app(app)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    @app.route("/")
    def home():
        scholarships = Scholarship.query.filter_by(active=True).all()
        return render_template("home.html", scholarships=scholarships)

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            if not username or not email or len(password) < 8:
                flash("Enter all details. Password must be at least 8 characters.", "danger")
            elif User.query.filter((User.username == username) | (User.email == email)).first():
                flash("Username or email already exists.", "danger")
            else:
                user = User(username=username, email=email)
                user.set_password(password)
                db.session.add(user)
                db.session.flush()
                db.session.add(StudentProfile(user_id=user.id))
                db.session.commit()
                flash("Account created. Please log in.", "success")
                return redirect(url_for("login"))
        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            user = User.query.filter_by(username=request.form.get("username", "")).first()
            if user and user.check_password(request.form.get("password", "")):
                login_user(user)
                return redirect(url_for("admin_dashboard" if user.role == "admin" else "student_dashboard"))
            flash("Invalid username or password.", "danger")
        return render_template("login.html")

    @app.route("/logout")
    @login_required
    def logout():
        logout_user()
        return redirect(url_for("home"))

    @app.route("/student")
    @login_required
    def student_dashboard():
        if current_user.role != "student":
            return redirect(url_for("admin_dashboard"))
        apps = Application.query.filter_by(user_id=current_user.id).order_by(Application.id.desc()).all()
        scholarships = Scholarship.query.filter_by(active=True).all()
        eligible = [s for s in scholarships if eligibility_result(current_user.profile, s)[0]]
        return render_template("student_dashboard.html", applications=apps, scholarships=scholarships, eligible=eligible)

    @app.route("/profile", methods=["GET", "POST"])
    @login_required
    def profile():
        if current_user.role != "student":
            abort(403)
        p = current_user.profile
        if request.method == "POST":
            p.full_name = request.form.get("full_name", "").strip()
            p.percentage = float(request.form.get("percentage") or 0)
            p.annual_income = float(request.form.get("annual_income") or 0)
            p.category = request.form.get("category", "").strip()
            p.course = request.form.get("course", "").strip()
            p.institution = request.form.get("institution", "").strip()
            p.year_of_study = int(request.form.get("year_of_study") or 1)
            db.session.commit()
            flash("Profile saved.", "success")
            return redirect(url_for("student_dashboard"))
        return render_template("profile.html", profile=p)

    @app.route("/scholarships")
    def scholarships():
        items = Scholarship.query.filter_by(active=True).all()
        return render_template("scholarships.html", scholarships=items)

    @app.route("/eligibility")
    @login_required
    def eligibility():
        items = Scholarship.query.filter_by(active=True).all()
        results = [(s, *eligibility_result(current_user.profile, s)) for s in items]
        return render_template("eligibility.html", results=results)

    @app.route("/apply/<int:scholarship_id>", methods=["GET", "POST"])
    @login_required
    def apply(scholarship_id):
        if current_user.role != "student":
            abort(403)
        s = db.get_or_404(Scholarship, scholarship_id)
        ok, reasons = eligibility_result(current_user.profile, s)
        if not ok:
            flash("You are not eligible: " + " ".join(reasons), "danger")
            return redirect(url_for("eligibility"))
        docs = [d.strip() for d in s.required_documents.splitlines() if d.strip()]
        if request.method == "POST":
            try:
                amount = float(request.form.get("amount_requested", "0"))
            except ValueError:
                amount = 0
            reason = request.form.get("reason", "").strip()
            if amount <= 0 or not reason:
                flash("Enter a valid requested amount and reason.", "danger")
                return render_template("apply.html", scholarship=s, docs=docs)
            application = Application(user_id=current_user.id, scholarship_id=s.id,
                                      amount_requested=amount, reason=reason)
            db.session.add(application)
            db.session.flush()
            for doc in docs:
                uploaded = request.files.get("document_" + doc)
                if uploaded and uploaded.filename:
                    safe_name = secure_filename(uploaded.filename)
                    ext = safe_name.rsplit(".", 1)[-1].lower() if "." in safe_name else ""
                    if ext not in ALLOWED_EXTENSIONS:
                        flash(f"Unsupported file type for {doc}. Use PDF, PNG or JPG.", "danger")
                        db.session.rollback()
                        return render_template("apply.html", scholarship=s, docs=docs)
                    stored = f"{current_user.id}_{application.id}_{secure_filename(doc)}_{safe_name}"
                    uploaded.save(os.path.join(app.config["UPLOAD_FOLDER"], stored))
                    db.session.add(ApplicationDocument(application_id=application.id,
                                                        document_type=doc, filename=stored))
            db.session.commit()
            flash("Application submitted successfully.", "success")
            return redirect(url_for("student_dashboard"))
        return render_template("apply.html", scholarship=s, docs=docs)

    @app.route("/admin")
    @login_required
    def admin_dashboard():
        if current_user.role != "admin":
            abort(403)
        apps = Application.query.order_by(Application.id.desc()).all()
        counts = {status: Application.query.filter_by(status=status).count()
                  for status in ["Pending", "Under Review", "Approved", "Rejected"]}
        return render_template("admin_dashboard.html", applications=apps, counts=counts,
                               student_count=User.query.filter_by(role="student").count())

    @app.route("/admin/application/<int:application_id>", methods=["GET", "POST"])
    @login_required
    def admin_application(application_id):
        if current_user.role != "admin":
            abort(403)
        item = db.get_or_404(Application, application_id)
        if request.method == "POST":
            status = request.form.get("status")
            if status not in {"Pending", "Under Review", "Approved", "Rejected"}:
                abort(400)
            item.status = status
            item.remarks = request.form.get("remarks", "").strip()
            db.session.commit()
            flash("Application status updated.", "success")
            return redirect(url_for("admin_dashboard"))
        return render_template("admin_application.html", application=item)

    @app.cli.command("init-db")
    def init_db():
        db.create_all()
        if not User.query.filter_by(username="admin").first():
            admin = User(username="admin", email="admin@example.com", role="admin")
            admin.set_password(os.getenv("ADMIN_PASSWORD", "change-admin-password"))
            db.session.add(admin)
        if Scholarship.query.count() == 0:
            examples = [
                Scholarship(name="SC/ST Scholarship", description="Category-based financial support.",
                            scholarship_type="Category Based", amount=35000, deadline=date(2027, 10, 15),
                            minimum_percentage=0, eligible_category="SC/ST"),
                Scholarship(name="Merit Scholarship", description="Financial support for strong academic performance.",
                            scholarship_type="Merit", amount=25000, deadline=date(2027, 10, 31),
                            minimum_percentage=80),
                Scholarship(name="Need Based Scholarship", description="Assistance for students from lower-income families.",
                            scholarship_type="Need Based", amount=30000, deadline=date(2027, 11, 15),
                            maximum_income=250000),
                Scholarship(name="Disability Scholarship", description="Support for eligible students with disabilities.",
                            scholarship_type="Disability", amount=40000, deadline=date(2027, 11, 30)),
                Scholarship(name="Minority Scholarship", description="Financial assistance for minority-community students.",
                            scholarship_type="Minority", amount=30000, deadline=date(2027, 12, 1)),
            ]
            db.session.add_all(examples)
        db.session.commit()
        print("Database initialized. Admin username: admin")

    with app.app_context():
        db.create_all()
    return app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
