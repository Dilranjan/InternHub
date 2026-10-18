
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="student")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Internship(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    company = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(100))
    location = db.Column(db.String(150))
    work_mode = db.Column(db.String(50))
    stipend = db.Column(db.String(100))
    duration = db.Column(db.String(100))
    description = db.Column(db.Text)
    skills = db.Column(db.Text)
    apply_url = db.Column(db.String(500))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Bookmark(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("user.id"), nullable=False
    )
    internship_id = db.Column(
        db.Integer, db.ForeignKey("internship.id"), nullable=False
    )
    __table_args__ = (
        db.UniqueConstraint("user_id", "internship_id"),
    )



class Application(db.Model):
    __tablename__ = "application"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("user.id"), nullable=False
    )
    internship_id = db.Column(
        db.Integer, db.ForeignKey("internship.id"), nullable=False
    )

    status = db.Column(db.String(30), default="Pending")
    cover_note = db.Column(db.Text)
    applied_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship("User", backref="applications")
    internship = db.relationship("Internship", backref="applications")

    __table_args__ = (
        db.UniqueConstraint(
            "user_id", "internship_id",
            name="unique_user_internship_application"
        ),
    )