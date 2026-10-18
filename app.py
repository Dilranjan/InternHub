import os
from flask import flash
from dotenv import load_dotenv
from flask import session
from functools import wraps
from werkzeug.security import check_password_hash
from flask import Flask, render_template, request, redirect, url_for
from werkzeug.security import generate_password_hash
from models import db, User, Internship, Bookmark, Application

# Load environment variables from .env
load_dotenv()

# Create Flask application
app = Flask(__name__)

# Configure secret key
app.config["SECRET_KEY"] = os.getenv(
    "SECRET_KEY", "dev-key-change-before-deployment"
)

# Configure MySQL database
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Connect database with Flask
db.init_app(app)




@app.route("/")
def home():
    q = request.args.get("q", "").strip()

    query = Internship.query.filter_by(is_active=True)

    if q:
        search_term = f"%{q}%"
        query = query.filter(
            db.or_(
                Internship.title.ilike(search_term),
                Internship.company.ilike(search_term),
                Internship.category.ilike(search_term),
                Internship.skills.ilike(search_term)
            )
        )

    internships = query.order_by(
        Internship.created_at.desc()
    ).all()

    return render_template(
        "index.html",
        internships=internships,
        user_name=session.get("user_name")
    )




@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(
            user.password_hash, password
        ):
            session["user_id"] = user.id
            session["user_name"] = user.name

            return redirect(url_for("home"))

        return render_template(
            "login.html",
            error="Invalid email or password."
        )

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))



@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or len(password) < 8:
            return render_template(
                "register.html",
                error="Enter valid details and a password of at least 8 characters."
            )

        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            return render_template(
                "register.html",
                error="This email is already registered."
            )

        user = User(
            name=name,
            email=email,
            password_hash=generate_password_hash(password),
            role="student"
        )

        db.session.add(user)
        db.session.commit()

        return redirect(url_for("login"))

    return render_template("register.html")



@app.route("/health")
def health():
    return {"status": "InternHub is running"}



def seed_internships():
    if Internship.query.count() == 0:
        samples = [
            Internship(
                title="Python Developer Intern",
                company="TechNova",
                category="Software Development",
                location="Remote",
                work_mode="Remote",
                stipend="₹8,000/month",
                duration="3 months",
                description="Work on Python applications.",
                skills="Python, Flask, SQL",
                apply_url="https://example.com"
            ),
            Internship(
                title="Web Development Intern",
                company="WebCraft",
                category="Web Development",
                location="India",
                work_mode="Hybrid",
                stipend="₹10,000/month",
                duration="2 months",
                description="Learn frontend and backend development.",
                skills="HTML, CSS, JavaScript",
                apply_url="https://example.com"
            ),
            Internship(
                title="Data Analyst Intern",
                company="DataSphere",
                category="Data Science",
                location="Remote",
                work_mode="Remote",
                stipend="₹7,000/month",
                duration="3 months",
                description="Practice data analysis and visualization.",
                skills="Python, Pandas, SQL",
                apply_url="https://example.com"
            )
        ]

        db.session.add_all(samples)
        db.session.commit()

@app.route("/bookmark/<int:internship_id>", methods=["POST"])
def bookmark_internship(internship_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    internship = db.session.get(Internship, internship_id)

    if internship is None or not internship.is_active:
        return "Internship not found", 404

    existing = Bookmark.query.filter_by(
        user_id=session["user_id"],
        internship_id=internship_id
    ).first()

    if existing:
        db.session.delete(existing)
        db.session.commit()
        flash("Internship removed from bookmarks.")
    else:
        bookmark = Bookmark(
            user_id=session["user_id"],
            internship_id=internship_id
        )
        db.session.add(bookmark)
        db.session.commit()
        flash("Internship saved to bookmarks.")

    return redirect(request.referrer or url_for("home"))


@app.route("/bookmarks")
def bookmarks():
    if "user_id" not in session:
        return redirect(url_for("login"))

    saved = Bookmark.query.filter_by(
        user_id=session["user_id"]
    ).all()

    internships = [
        item for item in
        [db.session.get(Internship, b.internship_id) for b in saved]
        if item is not None and item.is_active
    ]

    return render_template(
        "bookmarks.html",
        internships=internships,
        user_name=session.get("user_name")
    )

@app.route("/apply/<int:internship_id>", methods=["POST"])
def apply_internship(internship_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    internship = db.session.get(Internship, internship_id)

    if internship is None or not internship.is_active:
        return "Internship not found", 404

    existing = Application.query.filter_by(
        user_id=session["user_id"],
        internship_id=internship_id
    ).first()

    if existing:
        flash("You have already applied for this internship.")
    else:
        application = Application(
            user_id=session["user_id"],
            internship_id=internship_id,
            status="Pending"
        )

        db.session.add(application)
        db.session.commit()

        flash("Application submitted successfully!")

    return redirect(url_for("applications"))


@app.route("/applications")
def applications():
    if "user_id" not in session:
        return redirect(url_for("login"))

    records = Application.query.filter_by(
        user_id=session["user_id"]
    ).order_by(Application.applied_at.desc()).all()

    return render_template(
        "applications.html",
        applications=records,
        user_name=session.get("user_name")
    )

def admin_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))

        user = db.session.get(User, session["user_id"])

        if user is None or user.role != "admin":
            return "Access denied: Admin only", 403

        return view(*args, **kwargs)

    return wrapped_view


@app.route("/admin")
@admin_required
def admin_dashboard():
    applications = Application.query.order_by(
        Application.applied_at.desc()
    ).all()

    return render_template(
        "admin.html",
        applications=applications
    )

@app.route("/admin/application/<int:application_id>/status",
           methods=["POST"])
@admin_required
def update_application_status(application_id):
    application = db.session.get(Application, application_id)

    if application is None:
        return "Application not found", 404

    new_status = request.form.get("status", "").strip()

    allowed_statuses = {"Pending", "Shortlisted", "Rejected"}

    if new_status not in allowed_statuses:
        flash("Invalid application status.")
        return redirect(url_for("admin_dashboard"))

    application.status = new_status
    db.session.commit()

    flash("Application status updated successfully!")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/internship/add", methods=["GET", "POST"])
@admin_required
def add_internship():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        company = request.form.get("company", "").strip()

        if not title or not company:
            return render_template(
                "add_internship.html",
                error="Title and company are required."
            )

        internship = Internship(
            title=title,
            company=company,
            category=request.form.get("category", "").strip(),
            location=request.form.get("location", "").strip(),
            work_mode=request.form.get("work_mode", "").strip(),
            stipend=request.form.get("stipend", "").strip(),
            duration=request.form.get("duration", "").strip(),
            description=request.form.get("description", "").strip(),
            skills=request.form.get("skills", "").strip(),
            apply_url=request.form.get("apply_url", "").strip(),
            is_active=True
        )

        db.session.add(internship)
        db.session.commit()

        flash("Internship added successfully!")
        return redirect(url_for("admin_dashboard"))

    return render_template("add_internship.html")

@app.route("/admin/internships")
@admin_required
def admin_internships():
    internships = Internship.query.order_by(
        Internship.id.desc()
    ).all()

    return render_template(
        "admin_internships.html",
        internships=internships
    )


@app.route("/admin/internship/delete/<int:internship_id>", methods=["POST"])
@admin_required
def delete_internship(internship_id):
    internship = db.session.get(Internship, internship_id)

    if internship is None:
        return "Internship not found", 404

    # Related records ko pehle delete karein
    Application.query.filter_by(
        internship_id=internship_id
    ).delete()

    Bookmark.query.filter_by(
        internship_id=internship_id
    ).delete()

    db.session.delete(internship)
    db.session.commit()

    flash("Internship deleted successfully!")
    return redirect(url_for("admin_internships"))


@app.route("/admin/internship/edit/<int:internship_id>", methods=["GET", "POST"])
@admin_required
def edit_internship(internship_id):
    internship = db.session.get(Internship, internship_id)

    if internship is None:
        return "Internship not found", 404

    if request.method == "POST":
        internship.title = request.form.get("title", "").strip()
        internship.company = request.form.get("company", "").strip()
        internship.category = request.form.get("category", "").strip()
        internship.location = request.form.get("location", "").strip()
        internship.work_mode = request.form.get("work_mode", "").strip()
        internship.stipend = request.form.get("stipend", "").strip()
        internship.duration = request.form.get("duration", "").strip()
        internship.skills = request.form.get("skills", "").strip()
        internship.description = request.form.get("description", "").strip()
        internship.apply_url = request.form.get("apply_url", "").strip()

        if not internship.title or not internship.company:
            return render_template(
                "edit_internship.html",
                internship=internship,
                error="Title and company are required."
            )

        db.session.commit()
        flash("Internship updated successfully!")
        return redirect(url_for("admin_internships"))

    return render_template(
        "edit_internship.html",
        internship=internship
    )


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        seed_internships()
    app.run(host="0.0.0.0", port=5000, debug=True)