from flask import (
    Flask, render_template, request, redirect, url_for, session,
    jsonify, flash, send_file, render_template_string
)
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, date, time
from functools import wraps
from io import BytesIO
import pandas as pd
import os
import base64
import uuid
import cv2
import numpy as np

app = Flask(__name__)
app.secret_key = "vv_secret_key_2026"

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
FACE_UPLOAD_DIR = os.path.join(BASE_DIR, "static", "uploads", "staff_faces")
os.makedirs(FACE_UPLOAD_DIR, exist_ok=True)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///college.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# =========================================================
# MODELS
# =========================================================

class Department(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(30), unique=True, nullable=False)
    name = db.Column(db.String(120), nullable=False)
    years = db.Column(db.Integer, nullable=False)
    annual_fees = db.Column(db.Integer, nullable=False)
    total_students = db.Column(db.Integer, default=0)
    placements = db.Column(db.Integer, default=0)
    description = db.Column(db.Text, default="")


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)

    department_id = db.Column(db.Integer, db.ForeignKey("department.id"), nullable=True)
    section = db.Column(db.String(20), nullable=True)
    reg_no = db.Column(db.String(50), nullable=True)
    year = db.Column(db.Integer, nullable=True)

    email = db.Column(db.String(120), nullable=True)
    parent_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    staff_code = db.Column(db.String(50), nullable=True)
    face_image_path = db.Column(db.String(255), nullable=True)

    department = db.relationship("Department", backref="users", foreign_keys=[department_id])
    parent = db.relationship("User", remote_side=[id], backref="children", foreign_keys=[parent_id])


class Subject(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(30), unique=True, nullable=False)
    name = db.Column(db.String(120), nullable=False)
    credits = db.Column(db.Integer, default=3)

    department_id = db.Column(db.Integer, db.ForeignKey("department.id"), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    semester_no = db.Column(db.Integer, nullable=False)
    section = db.Column(db.String(20), nullable=False)

    department = db.relationship("Department", backref="subjects")


class SubjectAssignment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subject.id"), nullable=False)
    staff_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)

    subject = db.relationship("Subject", backref="staff_assignments")
    staff = db.relationship("User", backref="assigned_subjects", foreign_keys=[staff_id])


class Timetable(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    day = db.Column(db.String(20), nullable=False)
    period = db.Column(db.Integer, nullable=False)
    department = db.Column(db.String(30), nullable=False)
    section = db.Column(db.String(20), nullable=False)
    year = db.Column(db.Integer, nullable=True)

    subject = db.Column(db.String(120), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subject.id"), nullable=True)

    staff = db.Column(db.String(80), nullable=False)
    staff_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)

    completed = db.Column(db.Boolean, default=False)

    subject_ref = db.relationship("Subject", foreign_keys=[subject_id])
    staff_ref = db.relationship("User", foreign_keys=[staff_id])


class Marks(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    subject = db.Column(db.String(120), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subject.id"), nullable=True)
    internal1 = db.Column(db.Integer, default=0)
    internal2 = db.Column(db.Integer, default=0)
    model = db.Column(db.Integer, default=0)
    semester = db.Column(db.Integer, default=0)
    semester_no = db.Column(db.Integer, default=1)

    student = db.relationship("User", backref="marks")
    subject_ref = db.relationship("Subject", foreign_keys=[subject_id])


class GPA(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    semester_no = db.Column(db.Integer, nullable=False)
    gpa = db.Column(db.Float, default=0)
    credits = db.Column(db.Integer, default=0)

    student = db.relationship("User", backref="gpa_rows")


class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    attendance_date = db.Column(db.Date, default=date.today, nullable=False)
    login_time = db.Column(db.DateTime, nullable=True)
    status = db.Column(db.String(20), nullable=False)
    face_verified = db.Column(db.Boolean, default=False)
    verification_time = db.Column(db.DateTime, nullable=True)

    user = db.relationship("User", backref="attendance_rows")

    __table_args__ = (
        db.UniqueConstraint("user_id", "attendance_date", name="uq_user_attendance_date"),
    )


class StudentAttendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subject.id"), nullable=True)
    attendance_date = db.Column(db.Date, default=date.today, nullable=False)
    period = db.Column(db.Integer, nullable=True)
    status = db.Column(db.String(20), nullable=False)
    marked_by = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)

    student = db.relationship("User", foreign_keys=[student_id], backref="student_attendance")
    subject = db.relationship("Subject", foreign_keys=[subject_id], backref="student_attendance_rows")
    marker = db.relationship("User", foreign_keys=[marked_by])

    __table_args__ = (
        db.UniqueConstraint("student_id", "subject_id", "attendance_date", "period", name="uq_student_attendance_slot"),
    )


class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    message = db.Column(db.String(255), nullable=False)
    kind = db.Column(db.String(30), default="info")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_read = db.Column(db.Boolean, default=False)

    user = db.relationship("User", backref="notifications")


class Assignment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, default="")
    due_date = db.Column(db.Date, nullable=False)

    department_id = db.Column(db.Integer, db.ForeignKey("department.id"), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    section = db.Column(db.String(20), nullable=False)

    subject_id = db.Column(db.Integer, db.ForeignKey("subject.id"), nullable=True)
    created_by = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)

    department = db.relationship("Department", backref="assignments")
    subject = db.relationship("Subject", backref="assignments")
    creator = db.relationship("User", backref="created_assignments", foreign_keys=[created_by])


class ExamSchedule(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    department_id = db.Column(db.Integer, db.ForeignKey("department.id"), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    exam_type = db.Column(db.String(50), nullable=False)
    subject = db.Column(db.String(120), nullable=False)
    exam_date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.String(20), nullable=True)
    end_time = db.Column(db.String(20), nullable=True)
    hall = db.Column(db.String(50), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    department = db.relationship("Department", backref="exam_schedules")


class AdmissionInfo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    department_id = db.Column(db.Integer, db.ForeignKey("department.id"), nullable=False, unique=True)
    coordinator_name = db.Column(db.String(120), nullable=False)
    contact_number = db.Column(db.String(20), nullable=False)
    room_no = db.Column(db.String(50), nullable=False)
    admission_steps = db.Column(db.Text, nullable=False)

    department = db.relationship("Department", backref="admission_info", uselist=False)


class Hostel(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    total_slots = db.Column(db.Integer, nullable=False)
    allocated_slots = db.Column(db.Integer, default=0)


class HostelAllocation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    room_no = db.Column(db.String(50), nullable=False)

    student = db.relationship("User")


class StudyMaterial(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subject.id"), nullable=False)
    staff_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    material_type = db.Column(db.String(50), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    description = db.Column(db.Text, nullable=True)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

    subject = db.relationship("Subject", backref="materials")
    staff = db.relationship("User", backref="uploaded_materials")


# =========================================================
# FIXED DATA
# =========================================================

CLASS_SECTIONS = [
    "CSE A", "CSE B", "ECE A", "ECE B", "IT A",
    "CYBERSECURITY A", "CYBERSECURITY B", "AIML A", "AIML B", "MBA A"
]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
PERIODS = [1, 2, 3, 4, 5, 6]


# =========================================================
# HELPERS
# =========================================================

def current_user():
    if "id" not in session:
        return None
    return db.session.get(User, session["id"])

def pending_staff_user():
    if "temp_user_id" not in session:
        return None
    return db.session.get(User, session["temp_user_id"])

def role_home_endpoint(role):
    mapping = {
        "admin": "admin",
        "staff": "staff",
        "student": "student",
        "hod": "hod_dashboard",
        "advisor": "advisor_dashboard",
        "parent": "parent_dashboard"
    }
    return mapping.get(role, "home")

def finalize_login_session(user):
    session.pop("temp_user_id", None)
    session.pop("temp_role", None)
    session.pop("temp_name", None)
    session.pop("temp_username", None)

    session["user"] = user.username
    session["role"] = user.role
    session["id"] = user.id
    session["name"] = user.full_name

def role_required(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if "id" not in session:
                flash("Please login first")
                return redirect(url_for("login"))
            if session.get("role") not in roles:
                flash("Unauthorized access")
                return redirect(url_for("login"))
            return fn(*args, **kwargs)
        return wrapper
    return decorator

def create_notification(user_id, title, message, kind="info"):
    db.session.add(Notification(
        user_id=user_id,
        title=title,
        message=message,
        kind=kind
    ))

def get_latest_notifications(user_id, limit=10, kinds=None):
    query = Notification.query.filter_by(user_id=user_id)
    if kinds:
        query = query.filter(Notification.kind.in_(kinds))
    return query.order_by(Notification.created_at.desc()).limit(limit).all()

def cutoff_time():
    return time(9, 15)

def mark_staff_login_attendance(user, face_verified=True):
    if user.role not in ["staff", "hod", "advisor"]:
        return

    today = date.today()
    existing = Attendance.query.filter_by(user_id=user.id, attendance_date=today).first()
    now = datetime.now()

    if existing:
        existing.login_time = existing.login_time or now
        existing.face_verified = face_verified or existing.face_verified
        existing.verification_time = now if face_verified else existing.verification_time
        if existing.status == "Absent":
            existing.status = "Present" if now.time() <= cutoff_time() else "Late"
        db.session.commit()
        return

    status = "Present" if now.time() <= cutoff_time() else "Late"
    db.session.add(Attendance(
        user_id=user.id,
        attendance_date=today,
        login_time=now,
        status=status,
        face_verified=face_verified,
        verification_time=now if face_verified else None
    ))
    db.session.commit()

def ensure_absent_for_non_logged_staff():
    now = datetime.now()
    if now.time() <= cutoff_time():
        return

    today = now.date()
    staff_users = User.query.filter(User.role.in_(["staff", "hod", "advisor"])).all()
    existing_ids = {row.user_id for row in Attendance.query.filter_by(attendance_date=today).all()}

    changed = False
    for user in staff_users:
        if user.id not in existing_ids:
            db.session.add(Attendance(
                user_id=user.id,
                attendance_date=today,
                login_time=None,
                status="Absent",
                face_verified=False,
                verification_time=None
            ))
            changed = True

    if changed:
        db.session.commit()

def avg_student_attendance_percentage(student_id):
    total = StudentAttendance.query.filter_by(student_id=student_id).count()
    if total == 0:
        return 100.0
    present = StudentAttendance.query.filter_by(student_id=student_id, status="Present").count()
    return round((present / total) * 100, 2)

def grade_point_from_score(score):
    if score >= 90:
        return 10
    elif score >= 80:
        return 9
    elif score >= 70:
        return 8
    elif score >= 60:
        return 7
    elif score >= 50:
        return 6
    elif score >= 45:
        return 5
    return 0

def recalculate_gpa(student_id, semester_no):
    rows = Marks.query.filter_by(student_id=student_id, semester_no=semester_no).all()
    total_points = 0
    total_credits = 0
    earned_credits = 0

    for row in rows:
        credits = row.subject_ref.credits if row.subject_ref else 3
        gp = grade_point_from_score(row.semester)
        total_points += gp * credits
        total_credits += credits
        if gp > 0:
            earned_credits += credits

    gpa_value = round(total_points / total_credits, 2) if total_credits else 0.0

    gpa_row = GPA.query.filter_by(student_id=student_id, semester_no=semester_no).first()
    if not gpa_row:
        gpa_row = GPA(student_id=student_id, semester_no=semester_no)
        db.session.add(gpa_row)

    gpa_row.gpa = gpa_value
    gpa_row.credits = earned_credits

def get_cgpa_summary(student_id):
    rows = GPA.query.filter_by(student_id=student_id).order_by(GPA.semester_no.asc()).all()
    if not rows:
        return {
            "semester_rows": [],
            "cgpa": 0.0,
            "credits_earned": 0,
            "classification": "No Data"
        }

    total_points = 0
    total_credits = 0
    for row in rows:
        total_points += row.gpa * row.credits
        total_credits += row.credits

    cgpa = round(total_points / total_credits, 2) if total_credits else 0.0

    if cgpa >= 8.5:
        classification = "Distinction"
    elif cgpa >= 7.0:
        classification = "First Class"
    elif cgpa >= 6.0:
        classification = "Second Class"
    else:
        classification = "Needs Improvement"

    return {
        "semester_rows": rows,
        "cgpa": cgpa,
        "credits_earned": total_credits,
        "classification": classification
    }

def predict_student(student_id):
    attendance_pct = avg_student_attendance_percentage(student_id)
    marks_rows = Marks.query.filter_by(student_id=student_id).all()
    avg_internal = 0

    if marks_rows:
        avg_internal = round(sum((m.internal1 + m.internal2 + m.model) / 3 for m in marks_rows) / len(marks_rows), 2)

    gpa_rows = GPA.query.filter_by(student_id=student_id).order_by(GPA.semester_no.desc()).all()
    latest_gpa = gpa_rows[0].gpa if gpa_rows else 0

    score = 0
    if attendance_pct >= 85:
        score += 2
    elif attendance_pct >= 75:
        score += 1
    else:
        score -= 2

    if avg_internal >= 75:
        score += 2
    elif avg_internal >= 60:
        score += 1
    else:
        score -= 2

    if latest_gpa >= 8:
        score += 2
    elif latest_gpa >= 7:
        score += 1
    else:
        score -= 2

    predicted_gpa = round(
        max(4.0, min(9.9, ((attendance_pct / 10) * 0.3) + ((avg_internal / 10) * 0.4) + (latest_gpa * 0.3))),
        2
    )

    if score >= 4:
        risk = "Low"
        performance = "Strong"
    elif score >= 1:
        risk = "Medium"
        performance = "Average"
    else:
        risk = "High"
        performance = "At Risk"

    return {
        "attendance_pct": attendance_pct,
        "avg_internal": avg_internal,
        "latest_gpa": latest_gpa,
        "predicted_gpa": predicted_gpa,
        "risk": risk,
        "performance": performance
    }

def send_low_attendance_alert(student_id):
    student = db.session.get(User, student_id)
    if not student:
        return

    attendance_pct = avg_student_attendance_percentage(student_id)
    if attendance_pct < 75:
        exists = Notification.query.filter_by(
            user_id=student.id,
            title="Attendance Alert",
            message=f"Your attendance is {attendance_pct}%. It is below 75%.",
            kind="warning"
        ).first()
        if not exists:
            create_notification(
                student.id,
                "Attendance Alert",
                f"Your attendance is {attendance_pct}%. It is below 75%.",
                "warning"
            )

def send_parent_absence_alert(student_id, attendance_date, period=None):
    student = db.session.get(User, student_id)
    if student and student.parent_id:
        period_text = f", period {period}" if period else ""
        create_notification(
            student.parent_id,
            "Student Absence Notification",
            f"{student.full_name} was marked absent on {attendance_date.strftime('%d-%m-%Y')}{period_text}.",
            "danger"
        )

def notify_assignment_due(assignment):
    students = User.query.filter_by(
        role="student",
        department_id=assignment.department_id,
        year=assignment.year,
        section=assignment.section
    ).all()

    for student in students:
        create_notification(
            student.id,
            "Assignment Due Alert",
            f"{assignment.title} is due on {assignment.due_date.strftime('%d-%m-%Y')}.",
            "info"
        )

    subject_assignments = []
    if assignment.subject_id:
        subject_assignments = SubjectAssignment.query.filter_by(subject_id=assignment.subject_id).all()

    for sa in subject_assignments:
        create_notification(
            sa.staff_id,
            "Assignment Reminder",
            f"{assignment.title} is due on {assignment.due_date.strftime('%d-%m-%Y')}.",
            "info"
        )

def can_view_student(viewer, student):
    if not viewer or not student:
        return False

    if viewer.role == "admin":
        return True
    if viewer.role == "hod":
        return viewer.department_id == student.department_id
    if viewer.role == "advisor":
        return (
            viewer.department_id == student.department_id and
            viewer.year == student.year and
            viewer.section == student.section
        )
    if viewer.role == "student":
        return viewer.id == student.id
    if viewer.role == "parent":
        return student.parent_id == viewer.id
    if viewer.role == "staff":
        subject_ids = [sa.subject_id for sa in viewer.assigned_subjects]
        if not subject_ids:
            return False
        student_subject_ids = [m.subject_id for m in student.marks if m.subject_id]
        return bool(set(subject_ids) & set(student_subject_ids))

    return False

def users_for_scope(user):
    if user.role == "admin":
        return User.query.all()

    if user.role == "hod":
        return User.query.filter_by(department_id=user.department_id).all()

    if user.role == "advisor":
        return User.query.filter_by(
            department_id=user.department_id,
            year=user.year,
            section=user.section
        ).all()

    if user.role == "staff":
        assigned_subject_ids = [sa.subject_id for sa in user.assigned_subjects]
        if not assigned_subject_ids:
            return []
        students = User.query.filter_by(role="student").all()
        filtered = []
        for student in students:
            student_subject_ids = [m.subject_id for m in student.marks if m.subject_id]
            if set(student_subject_ids) & set(assigned_subject_ids):
                filtered.append(student)
        return filtered

    return []

def export_pdf_rows(title, rows, filename="report.pdf"):
    output = BytesIO()
    text = [title, ""]
    for row in rows:
        line = " | ".join([f"{k}: {v}" for k, v in row.items()])
        text.append(line)
    output.write("\n".join(text).encode("utf-8"))
    output.seek(0)
    return send_file(output, as_attachment=True, download_name=filename.replace(".pdf", ".txt"), mimetype="text/plain")

def export_excel_rows(rows, filename="report.xlsx"):
    df = pd.DataFrame(rows)
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Report", index=False)
    output.seek(0)
    return send_file(
        output,
        as_attachment=True,
        download_name=filename,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

def timetable_candidates_for_class(department_code, year, section):
    dept = Department.query.filter_by(code=department_code).first()
    if not dept:
        return []

    subjects = Subject.query.filter_by(
        department_id=dept.id,
        year=year,
        section=section
    ).all()

    candidates = []
    for sub in subjects:
        assign = SubjectAssignment.query.filter_by(subject_id=sub.id).first()
        if assign:
            for _ in range(3):
                candidates.append({
                    "subject_id": sub.id,
                    "subject_name": sub.name,
                    "staff_id": assign.staff_id,
                    "staff_username": assign.staff.username
                })
    return candidates

def generate_conflict_free_timetable(department_code, year, section):
    Timetable.query.filter_by(department=department_code, year=year, section=section).delete()
    db.session.commit()

    candidates = timetable_candidates_for_class(department_code, year, section)
    positions = [(day, period) for day in DAYS for period in PERIODS]
    solution = []

    staff_busy = set()
    class_busy = set()

    def backtrack(index, remaining):
        if not remaining:
            return True
        if index >= len(positions):
            return False

        day, period = positions[index]

        for i, item in enumerate(remaining):
            staff_key = (item["staff_id"], day, period)
            class_key = (day, period)

            same_subject_today = any(
                row["day"] == day and row["subject_id"] == item["subject_id"]
                for row in solution
            )

            if staff_key in staff_busy or class_key in class_busy or same_subject_today:
                continue

            solution.append({
                "day": day,
                "period": period,
                "subject_id": item["subject_id"],
                "subject_name": item["subject_name"],
                "staff_id": item["staff_id"],
                "staff_username": item["staff_username"]
            })

            staff_busy.add(staff_key)
            class_busy.add(class_key)

            new_remaining = remaining[:i] + remaining[i + 1:]
            if backtrack(index + 1, new_remaining):
                return True

            solution.pop()
            staff_busy.remove(staff_key)
            class_busy.remove(class_key)

        return backtrack(index + 1, remaining)

    ok = backtrack(0, candidates)
    if not ok:
        return False, "Unable to generate timetable with current assignments."

    for row in solution:
        print(f"Assigning timetable: day={row['day']}, period={row['period']}, subject={row['subject_name']}, staff_username={row['staff_username']}")
        db.session.add(Timetable(
            day=row["day"],
            period=row["period"],
            department=department_code,
            section=section,
            year=year,
            subject=row["subject_name"],
            subject_id=row["subject_id"],
            staff=row["staff_username"],
            staff_id=row["staff_id"],
            completed=False
        ))
    db.session.commit()
    return True, "Timetable generated successfully."


# =========================================================
# OPENCV FACE HELPERS
# =========================================================

def decode_base64_image(image_data):
    if not image_data:
        return None
    if "," in image_data:
        image_data = image_data.split(",", 1)[1]
    try:
        return base64.b64decode(image_data)
    except Exception:
        return None

def save_base64_face_image(image_data, prefix="staff_face"):
    image_bytes = decode_base64_image(image_data)
    if not image_bytes:
        return None

    filename = f"{prefix}_{uuid.uuid4().hex}.jpg"
    abs_path = os.path.join(FACE_UPLOAD_DIR, filename)
    with open(abs_path, "wb") as f:
        f.write(image_bytes)

    rel_path = os.path.join("static", "uploads", "staff_faces", filename).replace("\\", "/")
    return rel_path

def load_image_from_bytes(image_bytes):
    if not image_bytes:
        return None
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    return img

def extract_face_vector_from_image(image):
    if image is None:
        return None

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    face_cascade = cv2.CascadeClassifier(
        os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml")
    )

    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.2, minNeighbors=6, minSize=(100, 100))
    if len(faces) == 0:
        return None

    x, y, w, h = sorted(faces, key=lambda item: item[2] * item[3], reverse=True)[0]
    face = gray[y:y+h, x:x+w]
    face = cv2.equalizeHist(face)
    face = cv2.resize(face, (160, 160))
    return face

def compare_face_vectors(face_a, face_b):
    if face_a is None or face_b is None:
        return 0.0

    hist_a = cv2.calcHist([face_a], [0], None, [256], [0, 256])
    hist_b = cv2.calcHist([face_b], [0], None, [256], [0, 256])

    cv2.normalize(hist_a, hist_a)
    cv2.normalize(hist_b, hist_b)

    hist_score = cv2.compareHist(hist_a, hist_b, cv2.HISTCMP_CORREL)
    hist_score = max(0.0, min(1.0, float(hist_score)))

    mse = np.mean((face_a.astype("float") - face_b.astype("float")) ** 2)
    mse_score = max(0.0, 1.0 - (mse / 5000.0))

    abs_diff = np.mean(cv2.absdiff(face_a, face_b))
    diff_score = max(0.0, 1.0 - (abs_diff / 80.0))

    combined = (0.45 * hist_score) + (0.35 * mse_score) + (0.20 * diff_score)
    return round(combined, 4)

def validate_face_capture(image_data):
    image_bytes = decode_base64_image(image_data)
    if not image_bytes:
        return False, "Invalid captured image"

    image = load_image_from_bytes(image_bytes)
    if image is None:
        return False, "Unable to read captured image"

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    brightness = float(np.mean(gray))
    if brightness < 75:
        return False, "Lighting is too low. Please capture in better light"

    sharpness = cv2.Laplacian(gray, cv2.CV_64F).var()
    if sharpness < 80:
        return False, "Image is blurry. Please capture a clear face"

    face_cascade = cv2.CascadeClassifier(
        os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml")
    )

    faces = face_cascade.detectMultiScale(
        gray,
        scaleFactor=1.2,
        minNeighbors=6,
        minSize=(100, 100)
    )

    if len(faces) == 0:
        return False, "No face detected in captured image"

    x, y, w, h = sorted(faces, key=lambda item: item[2] * item[3], reverse=True)[0]

    img_h, img_w = gray.shape[:2]
    face_area_ratio = (w * h) / float(img_w * img_h)

    if face_area_ratio < 0.08:
        return False, "Face is too far. Please move closer"

    center_x = x + (w / 2)
    center_y = y + (h / 2)

    if abs(center_x - (img_w / 2)) > (img_w * 0.22) or abs(center_y - (img_h / 2)) > (img_h * 0.22):
        return False, "Keep your face in the center"

    return True, "Face detected"

def verify_staff_face(user, image_data):
    if not user or not user.face_image_path:
        return False, 0.0, "Reference face not registered"

    incoming_bytes = decode_base64_image(image_data)
    if not incoming_bytes:
        return False, 0.0, "Invalid captured image"

    incoming_img = load_image_from_bytes(incoming_bytes)
    if incoming_img is None:
        return False, 0.0, "Unable to read captured image"

    incoming_valid, incoming_msg = validate_face_capture(image_data)
    if not incoming_valid:
        return False, 0.0, incoming_msg

    reference_path = os.path.join(BASE_DIR, user.face_image_path.replace("/", os.sep))
    if not os.path.exists(reference_path):
        return False, 0.0, "Stored reference image not found"

    reference_img = cv2.imread(reference_path)
    if reference_img is None:
        return False, 0.0, "Unable to read stored reference image"

    face_incoming = extract_face_vector_from_image(incoming_img)
    if face_incoming is None:
        return False, 0.0, "No face detected in captured image"

    face_reference = extract_face_vector_from_image(reference_img)
    if face_reference is None:
        return False, 0.0, "No face detected in stored reference image"

    score = compare_face_vectors(face_reference, face_incoming)

    matched = score >= 0.34

    return matched, score, "Matched" if matched else "Face did not match strongly enough"


# =========================================================
# FACE TEMPLATES
# =========================================================

FACE_REGISTER_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Register Staff Face</title>
    <style>
        body{font-family:Arial,sans-serif;background:#f8fafc;margin:0;padding:30px}
        .box{max-width:850px;margin:auto;background:#fff;border-radius:22px;padding:28px;box-shadow:0 18px 45px rgba(15,23,42,.10)}
        h2{margin-top:0;color:#0f172a}
        p{color:#64748b;line-height:1.7}
        .video-wrap{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin:20px 0}
        video,canvas{width:100%;border-radius:18px;background:#e2e8f0;min-height:320px}
        .btns{display:flex;gap:12px;flex-wrap:wrap;margin-top:16px}
        button{border:none;padding:12px 16px;border-radius:14px;font-weight:700;cursor:pointer}
        .primary{background:#2563eb;color:#fff}
        .outline{background:#fff;color:#1d4ed8;border:1px solid #cfe0ff;text-decoration:none;display:inline-flex;align-items:center}
        .flash{background:#dcfce7;color:#166534;border:1px solid #bbf7d0;padding:12px 14px;border-radius:12px;margin-bottom:12px}
    </style>
</head>
<body>
<div class="box">
    {% with messages = get_flashed_messages() %}
        {% if messages %}
            {% for message in messages %}
                <div class="flash">{{ message }}</div>
            {% endfor %}
        {% endif %}
    {% endwith %}

    <h2>Register Staff Face</h2>
    <p>
        Admin is registering face for: <strong>{{ staff_name }}</strong><br>
        Capture a clear front face image with proper lighting.
        Low-light, blurry, far-distance and weak face captures will be rejected.
    </p>

    <form method="POST">
        <input type="hidden" name="image_data" id="imageData">

        <div class="video-wrap">
            <video id="video" autoplay playsinline></video>
            <canvas id="canvas"></canvas>
        </div>

        <div class="btns">
            <button type="button" class="outline" onclick="startCamera()">Open Camera</button>
            <button type="button" class="outline" onclick="captureImage()">Capture Face</button>
            <button type="submit" class="primary">Save Face Registration</button>
            <a class="outline" href="{{ back_url }}">Back</a>
        </div>
    </form>
</div>

<script>
let streamRef = null;

async function startCamera(){
    try{
        streamRef = await navigator.mediaDevices.getUserMedia({video:true, audio:false});
        document.getElementById('video').srcObject = streamRef;
    }catch(err){
        alert('Unable to access webcam');
    }
}

function captureImage(){
    const video = document.getElementById('video');
    const canvas = document.getElementById('canvas');
    const ctx = canvas.getContext('2d');

    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

    const dataUrl = canvas.toDataURL('image/jpeg', 0.95);
    document.getElementById('imageData').value = dataUrl;
    alert('Face captured. Now click Save Face Registration.');
}

window.onload = startCamera;
</script>
</body>
</html>
"""

FACE_AUTH_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Face Verification</title>
    <style>
        body{font-family:Arial,sans-serif;background:#f8fafc;margin:0;padding:30px}
        .box{max-width:850px;margin:auto;background:#fff;border-radius:22px;padding:28px;box-shadow:0 18px 45px rgba(15,23,42,.10)}
        h2{margin-top:0;color:#0f172a}
        p{color:#64748b;line-height:1.7}
        .video-wrap{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin:20px 0}
        video,canvas{width:100%;border-radius:18px;background:#e2e8f0;min-height:320px}
        .btns{display:flex;gap:12px;flex-wrap:wrap;margin-top:16px}
        button{border:none;padding:12px 16px;border-radius:14px;font-weight:700;cursor:pointer}
        .primary{background:#2563eb;color:#fff}
        .flash{background:#fee2e2;color:#991b1b;border:1px solid #fecaca;padding:12px 14px;border-radius:12px;margin-bottom:12px}
        .note{margin-top:14px;font-size:13px;color:#475569}
    </style>
</head>
<body>
<div class="box">
    {% with messages = get_flashed_messages() %}
        {% if messages %}
            {% for message in messages %}
                <div class="flash">{{ message }}</div>
            {% endfor %}
        {% endif %}
    {% endwith %}

    <h2>Staff Face Verification</h2>
    <p>
        Hello {{ user.full_name }}. Capture your live face image to complete attendance verification.
        Strong face match and proper lighting are required.
    </p>

    <form method="POST">
        <input type="hidden" name="image_data" id="imageData">

        <div class="video-wrap">
            <video id="video" autoplay playsinline></video>
            <canvas id="canvas"></canvas>
        </div>

        <div class="btns">
            <button type="button" onclick="startCamera()">Open Camera</button>
            <button type="button" onclick="captureImage()">Capture Face</button>
            <button type="submit" class="primary">Verify & Login</button>
        </div>

        <div class="note">
            Face update is disabled for staff accounts. Contact admin if face reset is required.
        </div>
    </form>
</div>

<script>
let streamRef = null;

async function startCamera(){
    try{
        streamRef = await navigator.mediaDevices.getUserMedia({video:true, audio:false});
        document.getElementById('video').srcObject = streamRef;
    }catch(err){
        alert('Unable to access webcam');
    }
}

function captureImage(){
    const video = document.getElementById('video');
    const canvas = document.getElementById('canvas');
    const ctx = canvas.getContext('2d');

    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

    const dataUrl = canvas.toDataURL('image/jpeg', 0.95);
    document.getElementById('imageData').value = dataUrl;
    alert('Face captured. Now click Verify & Login.');
}

window.onload = startCamera;
</script>
</body>
</html>
"""


# =========================================================
# CHATBOT
# =========================================================

def chatbot_reply(message):
    msg = message.lower().strip()

    departments = Department.query.all()
    staffs = User.query.filter(User.role.in_(["staff", "hod", "advisor"])).all()

    words = msg.replace(",", " ").split()
    reg_candidate = None

    for word in words:
        if word.isdigit() and len(word) >= 6:
            reg_candidate = word
            break

    if reg_candidate and ("mark" in msg or "marks" in msg or "marklist" in msg or "mark list" in msg):
        student = User.query.filter_by(role="student", reg_no=reg_candidate).first()

        if student:
            mark_list = Marks.query.filter_by(student_id=student.id).all()

            if not mark_list:
                return f"""
Student Name : {student.full_name}
Register Number : {student.reg_no}
Department : {student.department.name if student.department else 'N/A'}
Section : {student.section}

No marks entered yet.
""".strip()

            summary = get_cgpa_summary(student.id)
            reply = f"""
Student Name : {student.full_name}
Register Number : {student.reg_no}
Department : {student.department.name if student.department else 'N/A'}
Section : {student.section}
CGPA : {summary['cgpa']}
Classification : {summary['classification']}

Marks:
""".strip()

            for mark in mark_list:
                reply += f"\\n\\nSubject : {mark.subject}\\nInternal 1 : {mark.internal1}\\nInternal 2 : {mark.internal2}\\nModel Exam : {mark.model}\\nSemester Mark : {mark.semester}"

            return reply

        return "Student register number not found."

    if "fees" in msg or "fee" in msg:
        text = "Department-wise Annual Fees:\\n"
        for d in departments:
            text += f"{d.code} - ₹{d.annual_fees}\\n"
        return text.strip()

    return "Ask about departments, fees, marks, exam schedule or hostel slots."


# =========================================================
# CONTEXT PROCESSOR
# =========================================================

@app.context_processor
def inject_common():
    user = current_user()
    unread_count = 0
    if user:
        unread_count = Notification.query.filter_by(user_id=user.id, is_read=False).count()

    return {
        "logged_user": user,
        "session_role": session.get("role"),
        "unread_count": unread_count,
        "now": datetime.now
    }


# =========================================================
# PUBLIC ROUTES
# =========================================================

@app.route("/")
def home():
    print(">>> HOME ROUTE ACCESSED")
    departments = Department.query.all()
    print(f">>> Found {len(departments)} departments")
    return render_template("index.html", departments=departments)

@app.route("/departments")
def departments():
    departments = Department.query.all()
    return render_template("departments.html", departments=departments)

@app.route("/department/<int:dept_id>")
def department_detail(dept_id):
    dept = db.session.get(Department, dept_id)
    if not dept:
        return "<h2>Department Not Found</h2>", 404
    return render_template("department_detail.html", dept=dept)

@app.route("/admission-enquiry")
def admission():
    departments = Department.query.all()
    return render_template("admission_enquiry.html", departments=departments)

@app.route("/chatbot", methods=["GET", "POST"])
def chatbot():
    if request.method == "POST":
        data = request.get_json()
        message = data.get("message", "")
        reply = chatbot_reply(message)
        return jsonify({"reply": reply})
    return render_template("chatbot.html")


# =========================================================
# LOGIN / LOGOUT
# =========================================================

@app.route("/login", methods=["GET", "POST"])
def login():
    ensure_absent_for_non_logged_staff()

    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"].strip()

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password_hash, password):
            if user.role in ["staff", "hod", "advisor"]:
                session.clear()
                session["temp_user_id"] = user.id
                session["temp_role"] = user.role
                session["temp_name"] = user.full_name
                session["temp_username"] = user.username

                if not user.face_image_path:
                    flash("Face not registered for this staff account. Contact admin.")
                    return redirect(url_for("login"))

                return redirect(url_for("staff_face_auth"))

            finalize_login_session(user)
            return redirect(url_for(role_home_endpoint(user.role)))

        flash("Invalid login credentials")

    return render_template("login.html")

@app.route("/admin/staff/register-face", methods=["GET", "POST"])
@role_required("admin")
def staff_register_face():
    staff_id = request.args.get("staff_id", type=int)

    if not staff_id:
        flash("Staff ID is required")
        return redirect(url_for("admin"))

    user = db.session.get(User, staff_id)

    if not user or user.role not in ["staff", "hod", "advisor"]:
        flash("Valid staff account not found")
        return redirect(url_for("admin"))

    if request.method == "POST":
        image_data = request.form.get("image_data", "").strip()

        is_valid_face, face_msg = validate_face_capture(image_data)
        if not is_valid_face:
            flash(face_msg)
            return render_template_string(
                FACE_REGISTER_TEMPLATE,
                back_url=url_for("admin"),
                staff_name=user.full_name
            )

        saved_rel_path = save_base64_face_image(image_data, prefix=f"staff_{user.id}")
        if not saved_rel_path:
            flash("Please capture a clear image before saving.")
            return render_template_string(
                FACE_REGISTER_TEMPLATE,
                back_url=url_for("admin"),
                staff_name=user.full_name
            )

        user.face_image_path = saved_rel_path
        db.session.commit()

        flash(f"Face registered successfully for {user.full_name}")
        return redirect(url_for("admin"))

    return render_template_string(
        FACE_REGISTER_TEMPLATE,
        back_url=url_for("admin"),
        staff_name=user.full_name
    )

@app.route("/staff/face-auth", methods=["GET", "POST"])
def staff_face_auth():
    user = pending_staff_user()
    if not user or user.role not in ["staff", "hod", "advisor"]:
        flash("Please login first.")
        return redirect(url_for("login"))

    if not user.face_image_path:
        flash("No registered face found. Contact admin.")
        return redirect(url_for("login"))

    if request.method == "POST":
        image_data = request.form.get("image_data", "").strip()
        matched, score, message = verify_staff_face(user, image_data)

        if not matched:
            flash(f"{message}. Score: {score}")
            return render_template_string(FACE_AUTH_TEMPLATE, user=user)

        finalize_login_session(user)
        mark_staff_login_attendance(user, face_verified=True)
        flash(f"Face verified successfully. Attendance marked. Match score: {score}")
        return redirect(url_for(role_home_endpoint(user.role)))

    return render_template_string(FACE_AUTH_TEMPLATE, user=user)

@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully")
    return redirect(url_for("home"))


# =========================================================
# ADMIN ROUTES
# =========================================================

@app.route("/admin")
@role_required("admin")
def admin():
    departments = Department.query.all()
    staffs = User.query.filter(User.role.in_(["staff", "hod", "advisor"])).all()
    students = User.query.filter_by(role="student").all()
    parents = User.query.filter_by(role="parent").all()

    timetable = Timetable.query.order_by(Timetable.day, Timetable.period).all()
    exam_schedules = ExamSchedule.query.order_by(ExamSchedule.exam_date.asc()).all()
    admission_infos = AdmissionInfo.query.all()
    subjects = Subject.query.order_by(Subject.code.asc()).all()
    assignments = Assignment.query.order_by(Assignment.due_date.asc()).all()

    hostel = Hostel.query.first()
    if not hostel:
        hostel = Hostel(total_slots=300, allocated_slots=0)
        db.session.add(hostel)
        db.session.commit()

    remaining_slots = hostel.total_slots - hostel.allocated_slots
    hostel_allocations = HostelAllocation.query.all()

    return render_template(
        "admin_dashboard.html",
        departments=departments,
        staffs=staffs,
        students=students,
        parents=parents,
        subjects=subjects,
        assignments=assignments,
        timetable=timetable,
        exam_schedules=exam_schedules,
        class_sections=CLASS_SECTIONS,
        days=DAYS,
        admission_infos=admission_infos,
        hostel=hostel,
        remaining_slots=remaining_slots,
        hostel_allocations=hostel_allocations,
    )

# =========================================================
# ADMIN FEATURE PAGES (Standalone Routes)
# =========================================================

def _get_admin_common_data():
    """Helper to get common data for all admin feature pages."""
    departments = Department.query.all()
    staffs = User.query.filter(User.role.in_(["staff", "hod", "advisor"])).all()
    students = User.query.filter_by(role="student").all()
    parents = User.query.filter_by(role="parent").all()
    subjects = Subject.query.order_by(Subject.code.asc()).all()
    timetable = Timetable.query.order_by(Timetable.day, Timetable.period).all()
    exam_schedules = ExamSchedule.query.order_by(ExamSchedule.exam_date.asc()).all()
    hostel = Hostel.query.first()
    if not hostel:
        hostel = Hostel(total_slots=300, allocated_slots=0)
        db.session.add(hostel)
        db.session.commit()
    remaining_slots = hostel.total_slots - hostel.allocated_slots
    hostel_allocations = HostelAllocation.query.all()
    
    # Get HODs and Advisors for role assignment page
    hods = User.query.filter_by(role="hod").all()
    advisors = User.query.filter_by(role="advisor").all()
    
    return {
        "departments": departments,
        "staffs": staffs,
        "students": students,
        "parents": parents,
        "subjects": subjects,
        "timetable": timetable,
        "exam_schedules": exam_schedules,
        "hostel": hostel,
        "remaining_slots": remaining_slots,
        "hostel_allocations": hostel_allocations,
        "class_sections": CLASS_SECTIONS,
        "days": DAYS,
        "hods": hods,
        "advisors": advisors,
    }

@app.route("/admin/update-department")
@role_required("admin")
def update_department_page():
    return render_template("update_department.html", **_get_admin_common_data())

@app.route("/admin/staff-login")
@role_required("admin")
def staff_login_page():
    return render_template("staff_login.html", **_get_admin_common_data())

@app.route("/admin/student-login")
@role_required("admin")
def student_login_page():
    return render_template("student_login.html", **_get_admin_common_data())

@app.route("/admin/parent-login")
@role_required("admin")
def parent_login_page():
    return render_template("parent_login.html", **_get_admin_common_data())

@app.route("/admin/assign-role")
@role_required("admin")
def assign_role_page():
    return render_template("assign_role.html", **_get_admin_common_data())

@app.route("/admin/subjects")
@role_required("admin")
def subjects_page():
    return render_template("subjects.html", **_get_admin_common_data())

@app.route("/admin/assign-subject")
@role_required("admin")
def assign_subject_page():
    return render_template("assign_subject.html", **_get_admin_common_data())

@app.route("/admin/weekly-classes")
@role_required("admin")
def weekly_classes_page():
    return render_template("weekly_classes.html", **_get_admin_common_data())

@app.route("/admin/timetable-generate")
@role_required("admin")
def timetable_generate_page():
    return render_template("timetable_generate.html", **_get_admin_common_data())

@app.route("/admin/exams")
@role_required("admin")
def exams_page():
    return render_template("exams.html", **_get_admin_common_data())

@app.route("/admin/marks")
@role_required("admin")
def marks_page():
    return render_template("marks.html", **_get_admin_common_data())

@app.route("/admin/assignments")
@role_required("admin")
def assignments_page():
    return render_template("assignments.html", **_get_admin_common_data())

@app.route("/admin/admissions")
@role_required("admin")
def admissions_page():
    admission_infos = AdmissionInfo.query.all()
    data = _get_admin_common_data()
    data["admission_infos"] = admission_infos
    return render_template("admissions.html", **data)

@app.route("/admin/search")
@role_required("admin")
def search_page():
    return render_template("search.html", **_get_admin_common_data())

@app.route("/admin/exam-monitor")
@role_required("admin")
def exam_monitor_page():
    return render_template("exam_monitor.html", **_get_admin_common_data())

@app.route("/admin/timetable-monitor")
@role_required("admin")
def timetable_monitor_page():
    return render_template("timetable_monitor.html", **_get_admin_common_data())

@app.route("/admin/hostel")
@role_required("admin")
def hostel_page():
    return render_template("hostel.html", **_get_admin_common_data())

@app.route("/admin/hostel-allocation")
@role_required("admin")
def hostel_allocation_page():
    return render_template("hostel_allocation.html", **_get_admin_common_data())

@app.route("/admin/update-department/<int:dept_id>", methods=["POST"])
@role_required("admin")
def update_department(dept_id):
    dept = db.session.get(Department, dept_id)
    if not dept:
        flash("Department not found")
        return redirect(url_for("admin"))

    dept.annual_fees = int(request.form["annual_fees"])
    dept.years = int(request.form["years"])
    dept.total_students = int(request.form["total_students"])
    dept.placements = int(request.form["placements"])
    dept.description = request.form["description"]

    db.session.commit()
    flash("Department updated successfully")
    return redirect(url_for("admin"))

@app.route("/admin/add-staff", methods=["POST"])
@role_required("admin")
def add_staff():
    full_name = request.form["full_name"].strip()
    username = request.form["username"].strip()
    password = request.form["password"].strip()
    department_id = request.form["department_id"]
    image_data = request.form.get("image_data", "").strip()

    existing = User.query.filter_by(username=username).first()
    if existing:
        flash("Staff username already exists")
        return redirect(url_for("admin"))

    if not image_data:
        flash("Please capture staff face before creating staff login")
        return redirect(url_for("admin"))

    is_valid_face, face_msg = validate_face_capture(image_data)
    if not is_valid_face:
        flash(face_msg)
        return redirect(url_for("admin"))

    saved_rel_path = save_base64_face_image(image_data, prefix=f"staff_{username}")
    if not saved_rel_path:
        flash("Failed to save captured face image")
        return redirect(url_for("admin"))

    user = User(
        full_name=full_name,
        username=username,
        password_hash=generate_password_hash(password),
        role="staff",
        department_id=int(department_id) if department_id else None,
        staff_code=request.form.get("staff_code", "").strip() or None,
        email=request.form.get("email", "").strip() or None,
        face_image_path=saved_rel_path
    )

    db.session.add(user)
    db.session.commit()
    flash("Staff login created successfully with face registration")
    return redirect(url_for("admin"))

@app.route("/admin/add-student", methods=["POST"])
@role_required("admin")
def add_student():
    full_name = request.form["full_name"].strip()
    username = request.form["username"].strip()
    password = request.form["password"].strip()
    reg_no = request.form["reg_no"].strip()
    department_id = int(request.form["department_id"])
    section = request.form["section"].strip()
    year = int(request.form["year"])

    existing = User.query.filter_by(username=username).first()
    if existing:
        flash("Student username already exists")
        return redirect(url_for("admin"))

    user = User(
        full_name=full_name,
        username=username,
        password_hash=generate_password_hash(password),
        role="student",
        department_id=department_id,
        section=section,
        reg_no=reg_no,
        year=year,
        email=request.form.get("email", "").strip() or None
    )

    db.session.add(user)
    db.session.commit()
    flash("Student login created successfully")
    return redirect(url_for("admin"))

@app.route("/admin/add-parent", methods=["POST"])
@role_required("admin")
def add_parent():
    full_name = request.form["full_name"].strip()
    username = request.form["username"].strip()
    password = request.form["password"].strip()
    student_id = int(request.form["student_id"])

    existing = User.query.filter_by(username=username).first()
    if existing:
        flash("Parent username already exists")
        return redirect(url_for("admin"))

    parent = User(
        full_name=full_name,
        username=username,
        password_hash=generate_password_hash(password),
        role="parent",
        email=request.form.get("email", "").strip() or None
    )
    db.session.add(parent)
    db.session.commit()

    student = db.session.get(User, student_id)
    if not student:
        flash("Student not found")
        return redirect(url_for("admin"))

    student.parent_id = parent.id
    db.session.commit()

    flash("Parent created and linked successfully")
    return redirect(url_for("admin"))

@app.route("/admin/assign-role", methods=["POST"])
@role_required("admin")
def assign_role():
    user_id = int(request.form["user_id"])
    new_role = request.form["role"].strip()

    if new_role not in ["staff", "hod", "advisor"]:
        flash("Invalid role selected")
        return redirect(url_for("assign_role_page"))

    user = db.session.get(User, user_id)
    if not user:
        flash("User not found")
        return redirect(url_for("assign_role_page"))

    # Handle HOD assignment - replace old HOD for the department
    if new_role == "hod":
        department_id = request.form.get("department_id")
        if not department_id:
            flash("Department is required for HOD role")
            return redirect(url_for("assign_role_page"))
        
        department_id = int(department_id)
        # Remove existing HOD from this department
        existing_hod = User.query.filter_by(role="hod", department_id=department_id).first()
        if existing_hod:
            existing_hod.role = "staff"
        
        user.role = "hod"
        user.department_id = department_id
        user.year = None
        user.section = None
        db.session.commit()
        flash(f"HOD assigned successfully for department")
        return redirect(url_for("assign_role_page"))

    # Handle Advisor assignment - prevent duplicate advisor for same class
    if new_role == "advisor":
        department_id = request.form.get("department_id")
        year = request.form.get("year")
        section = request.form.get("section")
        
        if not department_id or not year or not section:
            flash("Department, Year and Section are required for Advisor role")
            return redirect(url_for("assign_role_page"))
        
        department_id = int(department_id)
        year = int(year)
        section = section.strip()
        
        # Check for existing advisor for this class
        existing_advisor = User.query.filter_by(
            role="advisor",
            department_id=department_id,
            year=year,
            section=section
        ).first()
        
        if existing_advisor:
            flash(f"Advisor already assigned for {section} section, {year} year. Please remove existing advisor first.")
            return redirect(url_for("assign_role_page"))
        
        user.role = "advisor"
        user.department_id = department_id
        user.year = year
        user.section = section
        db.session.commit()
        flash(f"Batch Advisor assigned successfully")
        return redirect(url_for("assign_role_page"))

    # Normal staff role
    user.role = new_role
    if request.form.get("department_id"):
        user.department_id = int(request.form["department_id"])
    if request.form.get("year"):
        user.year = int(request.form["year"])
    if request.form.get("section"):
        user.section = request.form["section"].strip()

    db.session.commit()
    flash(f"Role updated to {new_role.upper()} successfully")
    return redirect(url_for("assign_role_page"))

@app.route("/admin/edit-role/<int:user_id>", methods=["GET", "POST"])
@role_required("admin")
def edit_role(user_id):
    user = db.session.get(User, user_id)
    if not user or user.role not in ["hod", "advisor"]:
        flash("Invalid user or role")
        return redirect(url_for("assign_role_page"))
    
    if request.method == "POST":
        if user.role == "hod":
            new_dept = int(request.form["department_id"])
            # Replace old HOD
            existing_hod = User.query.filter_by(role="hod", department_id=new_dept).first()
            if existing_hod and existing_hod.id != user.id:
                existing_hod.role = "staff"
            user.department_id = new_dept
            db.session.commit()
            flash("HOD assignment updated")
        
        elif user.role == "advisor":
            new_dept = int(request.form["department_id"])
            new_year = int(request.form["year"])
            new_section = request.form["section"].strip()
            
            # Check for duplicate
            existing = User.query.filter(
                User.role == "advisor",
                User.department_id == new_dept,
                User.year == new_year,
                User.section == new_section,
                User.id != user_id
            ).first()
            
            if existing:
                flash("Another advisor already assigned to this class")
            else:
                user.department_id = new_dept
                user.year = new_year
                user.section = new_section
                db.session.commit()
                flash("Advisor assignment updated")
        
        return redirect(url_for("assign_role_page"))
    
    return render_template("edit_role.html", user=user, departments=Department.query.all())

@app.route("/admin/delete-role/<int:user_id>", methods=["POST"])
@role_required("admin")
def delete_role(user_id):
    user = db.session.get(User, user_id)
    if not user or user.role not in ["hod", "advisor"]:
        flash("Invalid user or role")
        return redirect(url_for("assign_role_page"))
    
    user.role = "staff"
    user.year = None
    user.section = None
    db.session.commit()
    flash(f"Role removed for {user.full_name}")
    return redirect(url_for("assign_role_page"))

@app.route("/admin/add-subject", methods=["POST"])
@role_required("admin")
def add_subject():
    code = request.form["code"].strip()
    name = request.form["name"].strip()
    department_id = int(request.form["department_id"])
    year = int(request.form["year"])
    semester_no = int(request.form["semester_no"])
    section = request.form["section"].strip()
    credits = int(request.form.get("credits", 3))

    existing = Subject.query.filter_by(code=code).first()
    if existing:
        flash("Subject code already exists")
        return redirect(url_for("admin"))

    row = Subject(
        code=code,
        name=name,
        credits=credits,
        department_id=department_id,
        year=year,
        semester_no=semester_no,
        section=section
    )
    db.session.add(row)
    db.session.commit()

    flash("Subject added successfully")
    return redirect(url_for("admin"))

@app.route("/admin/assign-subject-staff", methods=["POST"])
@role_required("admin")
def assign_subject_staff():
    subject_id = int(request.form["subject_id"])
    staff_id = int(request.form["staff_id"])

    subject = db.session.get(Subject, subject_id)
    staff = db.session.get(User, staff_id)

    if not subject or not staff:
        flash("Subject or staff not found")
        return redirect(url_for("admin"))

    if staff.role not in ["staff", "hod", "advisor"]:
        flash("Selected user is not staff")
        return redirect(url_for("admin"))

    existing = SubjectAssignment.query.filter_by(subject_id=subject_id).first()
    if existing:
        existing.staff_id = staff_id
    else:
        db.session.add(SubjectAssignment(subject_id=subject_id, staff_id=staff_id))

    db.session.commit()
    flash(f"{subject.name} assigned to {staff.full_name}")
    return redirect(url_for("admin"))

@app.route("/admin/add-timetable", methods=["POST"])
@role_required("admin")
def add_timetable():
    class_section = request.form["class_section"]
    day = request.form["day"]
    period_no = int(request.form["period_no"])

    subject_name = request.form.get("subject_name", "").strip()
    subject_id = request.form.get("subject_id", type=int)
    staff_id = int(request.form["staff_id"])

    parts = class_section.split()
    department_code = parts[0]
    section = parts[1]
    year = request.form.get("year", type=int)

    staff_user = db.session.get(User, staff_id)
    if not staff_user:
        flash("Staff not found")
        return redirect(url_for("admin"))

    subject_obj = db.session.get(Subject, subject_id) if subject_id else None
    if subject_obj:
        subject_name = subject_obj.name

    existing = Timetable.query.filter_by(
        day=day,
        period=period_no,
        department=department_code,
        section=section,
        year=year
    ).first()

    if existing:
        existing.subject = subject_name
        existing.subject_id = subject_obj.id if subject_obj else None
        existing.staff = staff_user.username
        existing.staff_id = staff_user.id
        existing.completed = False
    else:
        db.session.add(Timetable(
            day=day,
            period=period_no,
            department=department_code,
            section=section,
            year=year,
            subject=subject_name,
            subject_id=subject_obj.id if subject_obj else None,
            staff=staff_user.username,
            staff_id=staff_user.id,
            completed=False
        ))

    db.session.commit()
    flash("Class assigned successfully")
    return redirect(url_for("admin"))

@app.route("/admin/generate-timetable", methods=["POST"])
@role_required("admin")
def generate_timetable():
    department_code = request.form["department_code"].strip()
    year = int(request.form["year"])
    section = request.form["section"].strip()

    ok, message = generate_conflict_free_timetable(department_code, year, section)
    flash(message)
    return redirect(url_for("admin"))

@app.route("/admin/add-mark", methods=["POST"])
@role_required("admin")
def add_mark():
    student_id = int(request.form["student_id"])
    subject_name = request.form["subject_name"].strip()
    subject_id = request.form.get("subject_id", type=int)
    semester_no = int(request.form.get("semester_no", 1))

    existing = Marks.query.filter_by(
        student_id=student_id,
        subject=subject_name,
        semester_no=semester_no
    ).first()

    if existing:
        existing.subject_id = subject_id
        existing.internal1 = int(request.form["internal_1"])
        existing.internal2 = int(request.form["internal_2"])
        existing.model = int(request.form["model_exam"])
        existing.semester = int(request.form["semester"])
    else:
        db.session.add(Marks(
            student_id=student_id,
            subject=subject_name,
            subject_id=subject_id,
            internal1=int(request.form["internal_1"]),
            internal2=int(request.form["internal_2"]),
            model=int(request.form["model_exam"]),
            semester=int(request.form["semester"]),
            semester_no=semester_no
        ))

    recalculate_gpa(student_id, semester_no)
    send_low_attendance_alert(student_id)
    db.session.commit()

    flash("Marks saved successfully and GPA updated")
    return redirect(url_for("admin"))

@app.route("/admin/add-exam-schedule", methods=["POST"])
@role_required("admin")
def add_exam_schedule():
    department_id = int(request.form["department_id"])
    year = int(request.form["year"])
    exam_type = request.form["exam_type"].strip()
    subject = request.form["subject"].strip()
    exam_date = datetime.strptime(request.form["exam_date"], "%Y-%m-%d").date()
    start_time = request.form.get("start_time", "").strip()
    end_time = request.form.get("end_time", "").strip()
    hall = request.form.get("hall", "").strip()

    existing = ExamSchedule.query.filter_by(
        department_id=department_id,
        year=year,
        exam_type=exam_type,
        subject=subject,
        exam_date=exam_date
    ).first()

    if existing:
        flash("Exam schedule already exists")
        return redirect(url_for("admin"))

    db.session.add(ExamSchedule(
        department_id=department_id,
        year=year,
        exam_type=exam_type,
        subject=subject,
        exam_date=exam_date,
        start_time=start_time if start_time else None,
        end_time=end_time if end_time else None,
        hall=hall if hall else None
    ))
    db.session.commit()
    flash("Exam scheduled successfully")
    return redirect(url_for("admin"))

@app.route("/admin/add-admission-info", methods=["POST"])
@role_required("admin")
def add_admission_info():
    department_id = int(request.form["department_id"])
    coordinator_name = request.form["coordinator_name"].strip()
    contact_number = request.form["contact_number"].strip()
    room_no = request.form["room_no"].strip()
    admission_steps = request.form["admission_steps"].strip()

    existing = AdmissionInfo.query.filter_by(department_id=department_id).first()

    if existing:
        existing.coordinator_name = coordinator_name
        existing.contact_number = contact_number
        existing.room_no = room_no
        existing.admission_steps = admission_steps
        flash("Admission info updated successfully")
    else:
        db.session.add(AdmissionInfo(
            department_id=department_id,
            coordinator_name=coordinator_name,
            contact_number=contact_number,
            room_no=room_no,
            admission_steps=admission_steps
        ))
        flash("Admission info added successfully")

    db.session.commit()
    return redirect(url_for("admin"))

@app.route("/admin/update-hostel-slots", methods=["POST"])
@role_required("admin")
def update_hostel_slots():
    total_slots = int(request.form["total_slots"])

    hostel = Hostel.query.first()
    if not hostel:
        hostel = Hostel(total_slots=total_slots, allocated_slots=0)
        db.session.add(hostel)
    else:
        hostel.total_slots = total_slots

    db.session.commit()
    flash("Hostel slots updated successfully")
    return redirect(url_for("admin"))

@app.route("/admin/allocate-hostel", methods=["POST"])
@role_required("admin")
def allocate_hostel():
    student_id = int(request.form["student_id"])
    room_no = request.form["room_no"].strip()

    hostel = Hostel.query.first()
    if not hostel:
        flash("Hostel settings not found")
        return redirect(url_for("admin"))

    if hostel.allocated_slots >= hostel.total_slots:
        flash("No hostel slots available")
        return redirect(url_for("admin"))

    existing = HostelAllocation.query.filter_by(student_id=student_id).first()
    if existing:
        flash("Student already allocated hostel")
        return redirect(url_for("admin"))

    db.session.add(HostelAllocation(student_id=student_id, room_no=room_no))
    hostel.allocated_slots += 1

    db.session.commit()
    flash("Hostel room allocated successfully")
    return redirect(url_for("admin"))

@app.route("/admin/create-assignment", methods=["POST"])
@role_required("admin")
def create_assignment():
    title = request.form["title"].strip()
    description = request.form.get("description", "").strip()
    due_date = datetime.strptime(request.form["due_date"], "%Y-%m-%d").date()
    department_id = int(request.form["department_id"])
    year = int(request.form["year"])
    section = request.form["section"].strip()
    subject_id = request.form.get("subject_id", type=int)

    row = Assignment(
        title=title,
        description=description,
        due_date=due_date,
        department_id=department_id,
        year=year,
        section=section,
        subject_id=subject_id,
        created_by=session["id"]
    )
    db.session.add(row)
    db.session.commit()

    notify_assignment_due(row)
    db.session.commit()

    flash("Assignment created and notifications sent")
    return redirect(url_for("admin"))


# =========================================================
# ROLE DASHBOARDS
# =========================================================

@app.route("/hod")
@role_required("hod")
def hod_dashboard():
    user = current_user()
    students = User.query.filter_by(role="student", department_id=user.department_id).all()
    staffs = User.query.filter(
        User.role.in_(["staff", "hod", "advisor"]),
        User.department_id == user.department_id
    ).all()
    return render_template("hod_dashboard.html", students=students, staffs=staffs)


# =========================================================
# HOD Department Routes (accessible from Staff Dashboard)
# =========================================================

@app.route("/department/staff")
@role_required("hod")
def department_staff():
    user = current_user()
    staffs = User.query.filter(
        User.role.in_(["staff", "hod", "advisor"]),
        User.department_id == user.department_id
    ).all()
    return render_template("staff/department_staff.html", staffs=staffs, active_page="dept_staff", current_user=user, unread_notifications=0)


@app.route("/department/students")
@role_required("hod")
def department_students():
    user = current_user()
    students = User.query.filter_by(role="student", department_id=user.department_id).all()
    return render_template("staff/department_students.html", students=students, active_page="dept_students", current_user=user, unread_notifications=0)


@app.route("/department/reports")
@role_required("hod")
def department_reports():
    user = current_user()
    # Get department stats
    students = User.query.filter_by(role="student", department_id=user.department_id).all()
    staffs = User.query.filter(
        User.role.in_(["staff", "hod", "advisor"]),
        User.department_id == user.department_id
    ).all()
    subjects = Subject.query.filter_by(department_id=user.department_id).all()
    
    # Calculate averages
    total_att = 0
    total_gpa = 0
    for s in students:
        total_att += avg_student_attendance_percentage(s.id)
        summary = get_cgpa_summary(s.id)
        total_gpa += summary.get('cgpa', 0)
    
    avg_attendance = round(total_att / len(students), 1) if students else 0
    avg_gpa = round(total_gpa / len(students), 2) if students else 0
    
    return render_template(
        "staff/department_reports.html",
        active_page="dept_reports",
        students=students,
        staffs=staffs,
        subjects=subjects,
        avg_attendance=avg_attendance,
        avg_gpa=avg_gpa,
        total_students=len(students),
        total_staff=len(staffs),
        total_subjects=len(subjects),
        current_user=user,
        unread_notifications=0
    )


# =========================================================
# Advisor Class Routes (accessible from Staff Dashboard)
# =========================================================

@app.route("/advisor/students")
@role_required("advisor")
def advisor_students():
    user = current_user()
    students = User.query.filter_by(
        role="student",
        department_id=user.department_id,
        year=user.year,
        section=user.section
    ).all()
    return render_template("staff/advisor_students.html", students=students, active_page="class_students", current_user=user, unread_notifications=0)


@app.route("/advisor/performance")
@role_required("advisor")
def advisor_performance():
    user = current_user()
    students = User.query.filter_by(
        role="student",
        department_id=user.department_id,
        year=user.year,
        section=user.section
    ).all()
    
    student_data = []
    for s in students:
        summary = get_cgpa_summary(s.id)
        prediction = predict_student(s.id)
        attendance = avg_student_attendance_percentage(s.id)
        student_data.append({
            "student": s,
            "cgpa": summary.get('cgpa', 0),
            "credits": summary.get('credits_earned', 0),
            "prediction": prediction,
            "attendance": attendance
        })
    
    return render_template("staff/advisor_performance.html", student_data=student_data, active_page="class_performance", current_user=user, unread_notifications=0)


@app.route("/advisor/attendance")
@role_required("advisor")
def advisor_attendance():
    user = current_user()
    students = User.query.filter_by(
        role="student",
        department_id=user.department_id,
        year=user.year,
        section=user.section
    ).all()
    
    student_attendance = []
    for s in students:
        attendance_pct = avg_student_attendance_percentage(s.id)
        student_attendance.append({
            "student": s,
            "attendance_pct": attendance_pct
        })
    
    return render_template("staff/advisor_attendance.html", student_attendance=student_attendance, active_page="class_attendance", current_user=user, unread_notifications=0)


@app.route("/advisor")
@role_required("advisor")
def advisor_dashboard():
    user = current_user()
    students = User.query.filter_by(
        role="student",
        department_id=user.department_id,
        year=user.year,
        section=user.section
    ).all()
    # Redirect to staff dashboard with staff_module active
    return redirect(url_for("staff_dashboard", _anchor="staff-module"))

@app.route("/parent")
@role_required("parent")
def parent_dashboard():
    parent = current_user()
    children = User.query.filter_by(parent_id=parent.id).all()

    child_data = []
    for child in children:
        child_data.append({
            "student": child,
            "summary": get_cgpa_summary(child.id),
            "prediction": predict_student(child.id),
            "attendance_pct": avg_student_attendance_percentage(child.id)
        })

    dashboard_notifications = get_latest_notifications(parent.id, limit=10, kinds=["danger", "warning", "info"])
    absence_notifications = [n for n in dashboard_notifications if n.title == "Student Absence Notification"]

    return render_template(
        "parent_dashboard.html",
        child_data=child_data,
        dashboard_notifications=dashboard_notifications,
        absence_notifications=absence_notifications
    )


# =========================================================
# STAFF ROUTES
# =========================================================

@app.route("/staff")
@role_required("staff", "hod", "advisor")
def staff():
    # Redirect to new modular staff dashboard
    return redirect(url_for("staff_dashboard"))

@app.route("/complete/<int:id>", methods=["POST"])
@role_required("staff", "hod", "advisor")
def complete(id):
    item = db.session.get(Timetable, id)
    if not item:
        flash("Timetable row not found")
        return redirect(url_for("staff"))

    if item.staff != session.get("user"):
        flash("Unauthorized action")
        return redirect(url_for("staff"))

    item.completed = True
    db.session.commit()
    flash("Class marked as completed")
    return redirect(url_for("staff"))

@app.route("/staff/create-assignment", methods=["POST"])
@role_required("staff", "hod", "advisor")
def create_assignment_staff():
    title = request.form["title"].strip()
    description = request.form.get("description", "").strip()
    due_date = datetime.strptime(request.form["due_date"], "%Y-%m-%d").date()
    department_id = int(request.form["department_id"])
    year = int(request.form["year"])
    section = request.form["section"].strip()
    subject_id = request.form.get("subject_id", type=int)

    row = Assignment(
        title=title,
        description=description,
        due_date=due_date,
        department_id=department_id,
        year=year,
        section=section,
        subject_id=subject_id,
        created_by=session["id"]
    )
    db.session.add(row)
    db.session.commit()

    notify_assignment_due(row)
    db.session.commit()

    flash("Assignment created and notifications sent")

    role = session.get("role")
    if role == "staff":
        return redirect(url_for("staff"))
    if role == "hod":
        return redirect(url_for("hod_dashboard"))
    return redirect(url_for("advisor_dashboard"))


# =========================================================
# STAFF DASHBOARD ROUTES (NEW MODULAR STRUCTURE)
# =========================================================

@app.route("/staff/dashboard")
@role_required("staff", "hod", "advisor")
def staff_dashboard():
    user = current_user()
    
    # Get assigned subjects
    assigned_subjects = SubjectAssignment.query.filter_by(staff_id=user.id).all()
    assigned_subject_ids = [sa.subject_id for sa in assigned_subjects]
    
    # Today's classes from timetable
    today_str = date.today().strftime("%A")
    today_classes = Timetable.query.filter_by(staff=user.username, day=today_str).order_by(Timetable.period).all()
    
    # Total students from assigned subjects
    total_students = 0
    student_ids = set()
    if assigned_subject_ids:
        students = User.query.filter_by(role="student").all()
        for student in students:
            student_subject_ids = [m.subject_id for m in student.marks if m.subject_id]
            if set(student_subject_ids) & set(assigned_subject_ids):
                total_students += 1
                student_ids.add(student.id)
    
    # Today's attendance
    today = date.today()
    today_present = 0
    if student_ids:
        today_present = StudentAttendance.query.filter(
            StudentAttendance.student_id.in_(student_ids),
            StudentAttendance.attendance_date == today,
            StudentAttendance.status == "Present"
        ).count()
    
    # Notifications
    notifications = get_latest_notifications(user.id, limit=20)
    unread_notifications = len([n for n in notifications if not n.is_read])
    
    # Attendance summary by subject
    attendance_summary = []
    for sa in assigned_subjects:
        total = StudentAttendance.query.filter_by(subject_id=sa.subject_id).count()
        present = StudentAttendance.query.filter_by(subject_id=sa.subject_id, status="Present").count()
        absent = total - present
        percentage = round((present / total) * 100, 1) if total > 0 else 0
        
        # Get section from students
        section = sa.subject.section
        attendance_summary.append({
            "subject_name": sa.subject.name,
            "section": section,
            "total": total,
            "present": present,
            "absent": absent,
            "percentage": percentage
        })
    
    # Role-specific data
    department_name = user.department.name if user.department else None
    
    # HOD specific data
    dept_staff_count = 0
    dept_students_count = 0
    dept_subjects_count = 0
    dept_avg_attendance = 0
    
    if user.role == 'hod' and user.department_id:
        dept_staff_count = User.query.filter(
            User.role.in_(["staff", "hod", "advisor"]),
            User.department_id == user.department_id
        ).count()
        dept_students_count = User.query.filter_by(
            role="student",
            department_id=user.department_id
        ).count()
        dept_subjects_count = Subject.query.filter_by(
            department_id=user.department_id
        ).count()
        
        # Calculate average attendance for department
        dept_students = User.query.filter_by(role="student", department_id=user.department_id).all()
        total_att = 0
        for ds in dept_students:
            total_att += avg_student_attendance_percentage(ds.id)
        dept_avg_attendance = round(total_att / dept_students_count, 1) if dept_students_count > 0 else 0
    
    # Advisor specific data
    class_students_count = 0
    class_avg_gpa = 0.0
    class_avg_attendance = 0
    at_risk_count = 0
    
    if user.role == 'advisor' and user.department_id and user.year and user.section:
        class_students = User.query.filter_by(
            role="student",
            department_id=user.department_id,
            year=user.year,
            section=user.section
        ).all()
        class_students_count = len(class_students)
        
        # Calculate class average GPA
        total_gpa = 0
        total_att = 0
        for cs in class_students:
            summary = get_cgpa_summary(cs.id)
            total_gpa += summary.get('cgpa', 0)
            total_att += avg_student_attendance_percentage(cs.id)
        
        class_avg_gpa = round(total_gpa / class_students_count, 2) if class_students_count > 0 else 0
        class_avg_attendance = round(total_att / class_students_count, 1) if class_students_count > 0 else 0
        
        # Count at-risk students
        for cs in class_students:
            pred = predict_student(cs.id)
            if pred.get('risk') == 'High':
                at_risk_count += 1
    
    return render_template(
        "staff/dashboard.html",
        active_page="dashboard",
        today_classes=today_classes,
        total_students=total_students,
        today_present=today_present,
        notifications=notifications,
        unread_notifications=unread_notifications,
        assigned_subjects=assigned_subjects,
        attendance_summary=attendance_summary,
        current_user=user,
        department_name=department_name,
        # HOD data
        dept_staff_count=dept_staff_count,
        dept_students_count=dept_students_count,
        dept_subjects_count=dept_subjects_count,
        dept_avg_attendance=dept_avg_attendance,
        # Advisor data
        class_students_count=class_students_count,
        class_avg_gpa=class_avg_gpa,
        class_avg_attendance=class_avg_attendance,
        at_risk_count=at_risk_count
    )


@app.route("/staff/profile")
@role_required("staff", "hod", "advisor")
def staff_profile():
    user = current_user()
    
    # Get assigned subjects
    assigned_subjects = SubjectAssignment.query.filter_by(staff_id=user.id).all()
    
    # Login history (attendance records)
    login_history = Attendance.query.filter_by(user_id=user.id).order_by(Attendance.attendance_date.desc()).limit(30).all()
    
    # Notifications
    notifications = get_latest_notifications(user.id, limit=20)
    unread_notifications = len([n for n in notifications if not n.is_read])
    
    return render_template(
        "staff/profile.html",
        active_page="profile",
        assigned_subjects=assigned_subjects,
        login_history=login_history,
        current_user=user,
        notifications=notifications,
        unread_notifications=unread_notifications
    )


@app.route("/staff/profile/update", methods=["POST"])
@role_required("staff", "hod", "advisor")
def staff_update_profile():
    user = current_user()
    
    user.full_name = request.form.get("full_name", "").strip()
    user.email = request.form.get("email", "").strip()
    user.staff_code = request.form.get("staff_code", "").strip() or None
    
    db.session.commit()
    flash("Profile updated successfully")
    return redirect(url_for("staff_profile"))


@app.route("/staff/profile/change-password", methods=["POST"])
@role_required("staff", "hod", "advisor")
def staff_change_password():
    user = current_user()
    
    current_password = request.form.get("current_password", "")
    new_password = request.form.get("new_password", "")
    confirm_password = request.form.get("confirm_password", "")
    
    if not check_password_hash(user.password_hash, current_password):
        flash("Current password is incorrect")
        return redirect(url_for("staff_profile"))
    
    if new_password != confirm_password:
        flash("New passwords do not match")
        return redirect(url_for("staff_profile"))
    
    if len(new_password) < 6:
        flash("Password must be at least 6 characters")
        return redirect(url_for("staff_profile"))
    
    user.password_hash = generate_password_hash(new_password)
    db.session.commit()
    
    flash("Password changed successfully")
    return redirect(url_for("staff_profile"))


@app.route("/staff/timetable")
@role_required("staff", "hod", "advisor")
def staff_timetable():
    user = current_user()
    
    # Get full timetable
    timetable = Timetable.query.filter_by(staff=user.username).order_by(Timetable.day, Timetable.period).all()
    
    # Today's info
    today_str = date.today().strftime("%A")
    current_period = datetime.now().hour
    if current_period < 9:
        current_period = 1
    elif current_period < 10:
        current_period = 1
    elif current_period < 11:
        current_period = 2
    elif current_period < 12:
        current_period = 3
    elif current_period < 14:
        current_period = 4
    elif current_period < 15:
        current_period = 5
    else:
        current_period = 6
    
    today = date.today().strftime("%d-%m-%Y")
    
    # Build timetable map for grid
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    periods = [1, 2, 3, 4, 5, 6]
    timetable_map = {}
    
    for day in days:
        timetable_map[day] = {}
        for period in periods:
            entry = Timetable.query.filter_by(staff=user.username, day=day, period=period).first()
            if entry:
                timetable_map[day][period] = entry
    
    # Today's classes
    today_classes = Timetable.query.filter_by(staff=user.username, day=today_str).order_by(Timetable.period).all()
    
    # Notifications
    notifications = get_latest_notifications(user.id, limit=20)
    unread_notifications = len([n for n in notifications if not n.is_read])
    
    return render_template(
        "staff/timetable.html",
        active_page="timetable",
        timetable=timetable,
        timetable_map=timetable_map,
        days=days,
        periods=periods,
        today=today,
        today_str=today_str,
        current_period=current_period,
        today_classes=today_classes,
        current_user=user,
        notifications=notifications,
        unread_notifications=unread_notifications
    )


@app.route("/staff/attendance")
@role_required("staff", "hod", "advisor")  # Staff, HOD, and Advisor can access attendance
def staff_attendance():
    user = current_user()
    
    # Additional role validation - HOD and Advisor can only view, not take attendance
    if user.role in ["hod", "advisor"]:
        # Force view mode for HOD and Advisor
        active_tab = "view"
    else:
        active_tab = request.args.get("active_tab", "take")
    
    # Get assigned subjects
    assigned_subjects = SubjectAssignment.query.filter_by(staff_id=user.id).all()
    assigned_subject_ids = [sa.subject_id for sa in assigned_subjects]
    
    # Get filter parameters
    selected_subject_id = request.args.get("subject_id", "")
    selected_date = request.args.get("date", date.today().strftime("%Y-%m-%d"))
    selected_period = request.args.get("period", "")
    
    # View attendance filters
    filters = {
        "from_date": request.args.get("from_date", ""),
        "to_date": request.args.get("to_date", ""),
        "subject_id": request.args.get("filter_subject_id", ""),
        "section": request.args.get("filter_section", ""),
        "status": request.args.get("filter_status", ""),
        "student": request.args.get("filter_student", "")
    }
    
    students = []
    if selected_subject_id:
        # Get students for this subject based on year and section
        subject = db.session.get(Subject, int(selected_subject_id))
        if subject:
            students = User.query.filter_by(
                role="student",
                year=subject.year,
                section=subject.section
            ).all()
    
    # Get sections for filter
    sections = list(set([sa.subject.section for sa in assigned_subjects]))
    
    # View attendance records
    attendance_records = []
    attendance_stats = {"present": 0, "absent": 0, "percentage": 0}
    
    if active_tab == "view":
        query = StudentAttendance.query
        
        # Apply filters
        if filters["from_date"]:
            query = query.filter(StudentAttendance.attendance_date >= datetime.strptime(filters["from_date"], "%Y-%m-%d").date())
        if filters["to_date"]:
            query = query.filter(StudentAttendance.attendance_date <= datetime.strptime(filters["to_date"], "%Y-%m-%d").date())
        if filters["subject_id"]:
            query = query.filter(StudentAttendance.subject_id == int(filters["subject_id"]))
        elif assigned_subject_ids:
            query = query.filter(StudentAttendance.subject_id.in_(assigned_subject_ids))
        if filters["status"]:
            query = query.filter(StudentAttendance.status == filters["status"])
        if filters["student"]:
            query = query.join(User).filter(User.full_name.ilike(f"%{filters['student']}%"))
        
        attendance_records = query.order_by(StudentAttendance.attendance_date.desc()).limit(200).all()
        
        # Calculate stats
        if attendance_records:
            present_count = len([r for r in attendance_records if r.status == "Present"])
            total_count = len(attendance_records)
            attendance_stats = {
                "present": present_count,
                "absent": total_count - present_count,
                "percentage": round((present_count / total_count) * 100, 1) if total_count > 0 else 0
            }
    
    return render_template(
        "staff/attendance.html",
        active_page="attendance",
        active_tab=active_tab,
        assigned_subjects=assigned_subjects,
        selected_subject_id=selected_subject_id,
        selected_date=selected_date,
        selected_period=selected_period,
        students=students,
        sections=sections,
        filters=filters,
        attendance_records=attendance_records,
        attendance_stats=attendance_stats,
        current_user=user,
        notifications=get_latest_notifications(user.id, limit=20),
        unread_notifications=len([n for n in Notification.query.filter_by(user_id=user.id, is_read=False).all()])
    )


@app.route("/staff/attendance/save", methods=["POST"])
@role_required("staff", "hod", "advisor")
def staff_save_attendance():
    user = current_user()
    
    subject_id = request.form.get("subject_id", type=int)
    attendance_date = datetime.strptime(request.form.get("date", str(date.today())), "%Y-%m-%d").date()
    period = request.form.get("period", type=int)
    
    # Get all students for this subject
    subject = db.session.get(Subject, subject_id)
    if not subject:
        flash("Subject not found")
        return redirect(url_for("staff_attendance"))
    
    students = User.query.filter_by(
        role="student",
        year=subject.year,
        section=subject.section
    ).all()
    
    saved_count = 0
    absent_students = []
    for student in students:
        status = request.form.get(f"attendance_{student.id}", "Absent")
        
        # Check if already marked
        existing = StudentAttendance.query.filter_by(
            student_id=student.id,
            subject_id=subject_id,
            attendance_date=attendance_date,
            period=period
        ).first()
        
        if existing:
            existing.status = status
            existing.marked_by = user.id
        else:
            new_attendance = StudentAttendance(
                student_id=student.id,
                subject_id=subject_id,
                attendance_date=attendance_date,
                period=period,
                status=status,
                marked_by=user.id
            )
            db.session.add(new_attendance)
        
        # Track absent students for notification
        if status == "Absent":
            absent_students.append((student, subject))
        
        saved_count += 1
    
    db.session.commit()
    
    # Send notifications to parents for absent students
    for student, subject in absent_students:
        if student.parent_id:
            notification = Notification(
                user_id=student.parent_id,
                title="Student Absence Notification",
                message=f"Your child {student.full_name} was marked absent for {subject.name} on {attendance_date} (Period {period})",
                kind="danger"
            )
            db.session.add(notification)
    
    if absent_students:
        db.session.commit()
    
    flash(f"Attendance saved for {saved_count} students")
    return redirect(url_for("staff_attendance") + f"?subject_id={subject_id}&date={attendance_date}")


@app.route("/staff/attendance/export")
@role_required("staff", "hod", "advisor")
def staff_export_attendance():
    user = current_user()
    
    export_format = request.args.get("export", "excel")
    
    # Get assigned subjects
    assigned_subjects = SubjectAssignment.query.filter_by(staff_id=user.id).all()
    assigned_subject_ids = [sa.subject_id for sa in assigned_subjects]
    
    # Build query
    query = StudentAttendance.query
    if assigned_subject_ids:
        query = query.filter(StudentAttendance.subject_id.in_(assigned_subject_ids))
    
    # Apply filters
    from_date = request.args.get("from_date")
    to_date = request.args.get("to_date")
    subject_id = request.args.get("subject_id")
    status = request.args.get("status")
    student_name = request.args.get("student")
    
    if from_date:
        query = query.filter(StudentAttendance.attendance_date >= datetime.strptime(from_date, "%Y-%m-%d").date())
    if to_date:
        query = query.filter(StudentAttendance.attendance_date <= datetime.strptime(to_date, "%Y-%m-%d").date())
    if subject_id:
        query = query.filter(StudentAttendance.subject_id == int(subject_id))
    if status:
        query = query.filter(StudentAttendance.status == status)
    if student_name:
        query = query.join(User).filter(User.full_name.ilike(f"%{student_name}%"))
    
    records = query.order_by(StudentAttendance.attendance_date.desc()).all()
    
    # Create DataFrame
    data = []
    for r in records:
        student = db.session.get(User, r.student_id)
        subject = db.session.get(Subject, r.subject_id) if r.subject_id else None
        data.append({
            "Student Name": student.full_name if student else "N/A",
            "Register No": student.reg_no if student else "N/A",
            "Subject": subject.name if subject else "N/A",
            "Date": r.attendance_date.strftime("%d-%m-%Y"),
            "Period": r.period or "N/A",
            "Status": r.status
        })
    
    df = pd.DataFrame(data)
    
    if export_format == "pdf":
        # Simple CSV for now (PDF would require additional library)
        output = BytesIO()
        df.to_csv(index=False, encoding='utf-8')
        output.seek(0)
        return send_file(output, mimetype="text/csv", as_attachment=True, download_name="attendance.csv")
    else:
        output = BytesIO()
        df.to_excel(index=False, engine='openpyxl')
        output.seek(0)
        return send_file(output, mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", as_attachment=True, download_name="attendance.xlsx")


@app.route("/staff/marks")
@role_required("staff", "hod", "advisor")
def staff_marks():
    user = current_user()
    
    # Get assigned subjects
    assigned_subjects = SubjectAssignment.query.filter_by(staff_id=user.id).all()
    assigned_subject_ids = [sa.subject_id for sa in assigned_subjects]
    
    # Get parameters
    selected_subject_id = request.args.get("subject_id", "")
    selected_semester = request.args.get("semester", "1")
    exam_type = request.form.get("exam_type") or request.args.get("exam_type", "internal1")
    
    students = []
    existing_marks = {}
    
    if selected_subject_id:
        subject = db.session.get(Subject, int(selected_subject_id))
        if subject:
            # Get students for this subject
            students = User.query.filter_by(
                role="student",
                year=subject.year,
                section=subject.section
            ).all()
            
            # Get existing marks
            marks_records = Marks.query.filter_by(
                subject_id=subject.id,
                semester_no=int(selected_semester)
            ).all()
            
            for m in marks_records:
                if exam_type == "internal1":
                    existing_marks[m.student_id] = m.internal1
                elif exam_type == "internal2":
                    existing_marks[m.student_id] = m.internal2
                elif exam_type == "model":
                    existing_marks[m.student_id] = m.model
                else:
                    existing_marks[m.student_id] = m.semester
    
    # Get all previously entered marks for summary
    all_marks = []
    if assigned_subject_ids:
        for sa in assigned_subjects:
            for sem in range(1, 9):
                for exam in ["internal1", "internal2", "model", "semester"]:
                    count = Marks.query.filter_by(subject_id=sa.subject_id, semester_no=sem).count()
                    if count > 0:
                        avg = db.session.query(db.func.avg(
                            db.case(
                                (exam == "internal1", Marks.internal1),
                                (exam == "internal2", Marks.internal2),
                                (exam == "model", Marks.model),
                                else_=Marks.semester
                            )
                        )).filter_by(subject_id=sa.subject_id, semester_no=sem).scalar()
                        
                        all_marks.append({
                            "subject_id": sa.subject_id,
                            "subject_name": sa.subject.name,
                            "semester": sem,
                            "exam_type": exam,
                            "count": count,
                            "avg": round(avg, 1) if avg else 0
                        })
    
    return render_template(
        "staff/marks.html",
        active_page="marks",
        assigned_subjects=assigned_subjects,
        selected_subject_id=selected_subject_id,
        selected_semester=selected_semester,
        exam_type=exam_type,
        students=students,
        existing_marks=existing_marks,
        all_marks=all_marks,
        current_user=user,
        notifications=get_latest_notifications(user.id, limit=20),
        unread_notifications=len([n for n in Notification.query.filter_by(user_id=user.id, is_read=False).all()])
    )


@app.route("/staff/marks/save", methods=["POST"])
@role_required("staff", "hod", "advisor")
def staff_save_marks():
    user = current_user()
    
    subject_id = request.form.get("subject_id", type=int)
    semester = request.form.get("semester", type=int)
    exam_type = request.form.get("exam_type")
    
    subject = db.session.get(Subject, subject_id)
    if not subject:
        flash("Subject not found")
        return redirect(url_for("staff_marks"))
    
    # Get students
    students = User.query.filter_by(
        role="student",
        year=subject.year,
        section=subject.section
    ).all()
    
    saved_count = 0
    for student in students:
        marks_value = request.form.get(f"marks_{student.id}", type=int)
        
        if marks_value is not None:
            # Check if marks exist
            existing = Marks.query.filter_by(
                student_id=student.id,
                subject_id=subject_id,
                semester_no=semester
            ).first()
            
            if existing:
                if exam_type == "internal1":
                    existing.internal1 = marks_value
                elif exam_type == "internal2":
                    existing.internal2 = marks_value
                elif exam_type == "model":
                    existing.model = marks_value
                else:
                    existing.semester = marks_value
            else:
                new_marks = Marks(
                    student_id=student.id,
                    subject=subject.name,
                    subject_id=subject_id,
                    semester_no=semester,
                    internal1=marks_value if exam_type == "internal1" else 0,
                    internal2=marks_value if exam_type == "internal2" else 0,
                    model=marks_value if exam_type == "model" else 0,
                    semester=marks_value if exam_type == "semester" else 0
                )
                db.session.add(new_marks)
            
            saved_count += 1
    
    db.session.commit()
    flash(f"Marks saved for {saved_count} students")
    return redirect(url_for("staff_marks") + f"?subject_id={subject_id}&semester={semester}&exam_type={exam_type}")


@app.route("/staff/subjects")
@role_required("staff", "hod", "advisor")
def staff_subjects():
    user = current_user()
    
    # Get assigned subjects
    assigned_subjects = SubjectAssignment.query.filter_by(staff_id=user.id).all()
    
    # Get stats for each subject
    subject_stats = {}
    subject_students = {}
    subject_materials = {}
    
    for sa in assigned_subjects:
        subject = sa.subject
        
        # Get students
        students = User.query.filter_by(
            role="student",
            year=subject.year,
            section=subject.section
        ).all()
        
        student_list = []
        for student in students:
            # Calculate attendance
            total = StudentAttendance.query.filter_by(student_id=student.id, subject_id=subject.id).count()
            present = StudentAttendance.query.filter_by(student_id=student.id, subject_id=subject.id, status="Present").count()
            attendance = round((present / total) * 100, 1) if total > 0 else 100
            
            student_list.append({
                "id": student.id,
                "reg_no": student.reg_no,
                "full_name": student.full_name,
                "section": student.section,
                "attendance": attendance
            })
        
        # Get materials
        materials = StudyMaterial.query.filter_by(subject_id=subject.id).order_by(StudyMaterial.uploaded_at.desc()).all()
        
        subject_stats[subject.id] = {
            "students": len(students),
            "attendance": round(sum(s["attendance"] for s in student_list) / len(student_list), 1) if student_list else 0,
            "materials": len(materials)
        }
        subject_students[subject.id] = student_list
        subject_materials[subject.id] = materials
    
    return render_template(
        "staff/subjects.html",
        active_page="subjects",
        assigned_subjects=assigned_subjects,
        subject_stats=subject_stats,
        subject_students=subject_students,
        subject_materials=subject_materials,
        current_user=user,
        notifications=get_latest_notifications(user.id, limit=20),
        unread_notifications=len([n for n in Notification.query.filter_by(user_id=user.id, is_read=False).all()])
    )


@app.route("/staff/material/upload", methods=["POST"])
@role_required("staff", "hod", "advisor")
def staff_upload_material():
    user = current_user()
    
    subject_id = request.form.get("subject_id", type=int)
    material_type = request.form.get("material_type", "other")
    description = request.form.get("description", "")
    
    if "file" not in request.files:
        flash("No file selected")
        return redirect(url_for("staff_subjects"))
    
    file = request.files["file"]
    if file.filename == "":
        flash("No file selected")
        return redirect(url_for("staff_subjects"))
    
    # Save file
    upload_dir = os.path.join(BASE_DIR, "static", "uploads", "study_materials")
    os.makedirs(upload_dir, exist_ok=True)
    
    filename = f"{subject_id}_{user.id}_{datetime.now().strftime('%Y%m%d%H%M%S')}_{file.filename}"
    file_path = os.path.join(upload_dir, filename)
    file.save(file_path)
    
    # Create database record
    material = StudyMaterial(
        subject_id=subject_id,
        staff_id=user.id,
        material_type=material_type,
        filename=file.filename,
        file_path=f"static/uploads/study_materials/{filename}",
        description=description
    )
    db.session.add(material)
    db.session.commit()
    
    flash("Material uploaded successfully")
    return redirect(url_for("staff_subjects"))


@app.route("/staff/material/download/<int:material_id>")
@role_required("staff", "hod", "advisor")
def download_material(material_id):
    material = db.session.get(StudyMaterial, material_id)
    if not material:
        flash("Material not found")
        return redirect(url_for("staff_subjects"))
    
    return send_file(material.file_path, as_attachment=True)


@app.route("/staff/notifications")
@role_required("staff", "hod", "advisor")
def staff_notifications():
    user = current_user()
    
    all_notifications = Notification.query.filter_by(user_id=user.id).order_by(Notification.created_at.desc()).all()
    unread_notifications = [n for n in all_notifications if not n.is_read]
    unread_count = len(unread_notifications)
    
    return render_template(
        "staff/notifications.html",
        active_page="notifications",
        all_notifications=all_notifications,
        unread_notifications=unread_count,
        notifications=all_notifications,
        current_user=user
    )


@app.route("/staff/notifications/read/<int:notif_id>")
@role_required("staff", "hod", "advisor")
def staff_mark_read(notif_id):
    notif = db.session.get(Notification, notif_id)
    if notif and notif.user_id == session.get("id"):
        notif.is_read = True
        db.session.commit()
    
    return redirect(url_for("staff_notifications"))


@app.route("/staff/notifications/read-all")
@role_required("staff", "hod", "advisor")
def staff_mark_all_read():
    user = current_user()
    
    Notification.query.filter_by(user_id=user.id, is_read=False).update({"is_read": True})
    db.session.commit()
    
    flash("All notifications marked as read")
    return redirect(url_for("staff_notifications"))


# =========================================================
# STUDENT ROUTES
# =========================================================

@app.route("/student")
@role_required("student")
def student():
    student_id = session.get("id")
    student_user = db.session.get(User, student_id)
    marks = Marks.query.filter_by(student_id=student_id).all()

    summary = get_cgpa_summary(student_id)
    prediction = predict_student(student_id)
    attendance_pct = avg_student_attendance_percentage(student_id)

    dashboard_notifications = get_latest_notifications(student_id, limit=10, kinds=["warning", "info"])
    attendance_alerts = [n for n in dashboard_notifications if n.title == "Attendance Alert"]
    assignment_notifications = [n for n in dashboard_notifications if "Assignment" in n.title]

    # Get today's timetable
    today = date.today()
    today_name = today.strftime("%a")
    day_map = {"Mon": "Monday", "Tue": "Tuesday", "Wed": "Wednesday", "Thu": "Thursday", "Fri": "Friday", "Sat": "Saturday"}
    today_full = day_map.get(today_name, "Monday")

    # Get department code from department relationship
    dept_code = student_user.department.code if student_user.department else None

    timetable_entries = []
    if dept_code:
        timetable_entries = Timetable.query.filter_by(
            department=dept_code,
            year=student_user.year,
            section=student_user.section,
            day=today_full
        ).order_by(Timetable.period).all()

    today_timetable = []
    for entry in timetable_entries:
        staff_user = db.session.get(User, entry.staff_id) if entry.staff_id else None
        staff_name = staff_user.full_name if staff_user else "TBA"
        subject_obj = db.session.get(Subject, entry.subject_id) if entry.subject_id else None
        subject_name = subject_obj.name if subject_obj else "TBA"
        today_timetable.append({
            "period": entry.period,
            "subject": subject_name,
            "staff": staff_name
        })

    return render_template(
        "student_dashboard.html",
        student=student_user,
        marks=marks,
        summary=summary,
        prediction=prediction,
        attendance_pct=attendance_pct,
        dashboard_notifications=dashboard_notifications,
        attendance_alerts=attendance_alerts,
        assignment_notifications=assignment_notifications,
        today_timetable=today_timetable
    )


@app.route("/student/details")
@role_required("student", "admin", "staff", "hod", "advisor")
def student_details():
    student_id = session.get("id")
    student_user = db.session.get(User, student_id)
    return render_template("student/details.html", student=student_user)


@app.route("/student/predictive")
@role_required("student", "admin", "staff", "hod", "advisor")
def student_predictive():
    student_id = session.get("id")
    student_user = db.session.get(User, student_id)
    prediction = predict_student(student_id)
    attendance_pct = avg_student_attendance_percentage(student_id)
    return render_template("student/predictive.html", student=student_user, prediction=prediction, attendance_pct=attendance_pct)


@app.route("/student/gpa")
@role_required("student", "admin", "staff", "hod", "advisor")
def student_gpa():
    student_id = session.get("id")
    student_user = db.session.get(User, student_id)
    summary = get_cgpa_summary(student_id)
    return render_template("student/gpa.html", student=student_user, summary=summary)


@app.route("/student/summary")
@role_required("student", "admin", "staff", "hod", "advisor")
def student_summary():
    student_id = session.get("id")
    student_user = db.session.get(User, student_id)
    marks = Marks.query.filter_by(student_id=student_id).all()
    summary = get_cgpa_summary(student_id)
    return render_template("student/summary.html", student=student_user, marks=marks, summary=summary)


@app.route("/student/marks")
@role_required("student", "admin", "staff", "hod", "advisor")
def student_marks():
    student_id = session.get("id")
    student_user = db.session.get(User, student_id)
    marks = Marks.query.filter_by(student_id=student_id).all()
    return render_template("student/marks.html", student=student_user, marks=marks)


@app.route("/student/attendance")
@role_required("student", "admin", "staff", "hod", "advisor")
def student_attendance():
    student_id = session.get("id")
    student_user = db.session.get(User, student_id)
    attendance_pct = avg_student_attendance_percentage(student_id)

    # Get attendance records
    attendance_records = db.session.query(
        StudentAttendance, Subject
    ).join(Subject, StudentAttendance.subject_id == Subject.id).filter(
        StudentAttendance.student_id == student_id
    ).order_by(StudentAttendance.attendance_date.desc()).limit(50).all()

    records = []
    for att, subj in attendance_records:
        records.append({
            "subject_name": subj.name,
            "attendance_date": att.attendance_date,
            "period": att.period,
            "status": att.status
        })

    return render_template("student/attendance.html", student=student_user, attendance_pct=attendance_pct, attendance_records=records)


@app.route("/student/timetable")
@role_required("student", "admin", "staff", "hod", "advisor")
def student_timetable():
    student_id = session.get("id")
    student_user = db.session.get(User, student_id)

    # Use department CODE (not name) to match Timetable storage
    timetable_entries = Timetable.query.filter_by(
        department=student_user.department.code if student_user.department else None,
        year=student_user.year,
        section=student_user.section
    ).order_by(Timetable.day, Timetable.period).all()

    timetable = {}
    for entry in timetable_entries:
        staff_user = db.session.get(User, entry.staff_id) if entry.staff_id else None
        staff_name = staff_user.full_name if staff_user else "TBA"
        subject_obj = db.session.get(Subject, entry.subject_id) if entry.subject_id else None
        subject_name = subject_obj.name if subject_obj else "TBA"
        key = f"{entry.day[:3]}_{entry.period}"
        timetable[key] = {"subject": subject_name, "staff": staff_name}

    return render_template("student/timetable.html", student=student_user, timetable=timetable)


@app.route("/student/materials")
@role_required("student", "admin", "staff", "hod", "advisor")
def student_materials():
    student_id = session.get("id")
    student_user = db.session.get(User, student_id)

    # Get subjects for student's department/year/section
    subjects = Subject.query.filter_by(
        department_id=student_user.department_id,
        year=student_user.year
    ).all()

    subject_ids = [s.id for s in subjects]

    # Get materials for those subjects
    materials = StudyMaterial.query.filter(StudyMaterial.subject_id.in_(subject_ids)).order_by(StudyMaterial.uploaded_at.desc()).all() if subject_ids else []

    return render_template("student/materials.html", student=student_user, materials=materials)

@app.route("/student/<int:student_id>")
@role_required("admin", "staff", "hod", "advisor", "student", "parent")
def student_detail(student_id):
    viewer = current_user()
    student = db.session.get(User, student_id)

    if not student:
        flash("Student not found")
        return redirect(url_for("login"))

    if not can_view_student(viewer, student):
        flash("Unauthorized access")
        return redirect(url_for("login"))

    marks = Marks.query.filter_by(student_id=student_id).all()
    summary = get_cgpa_summary(student_id)
    prediction = predict_student(student_id)
    attendance_pct = avg_student_attendance_percentage(student_id)

    subjects = []
    if viewer.role in ["staff", "hod", "advisor", "admin"]:
        subjects = Subject.query.filter_by(
            department_id=student.department_id,
            year=student.year,
            section=student.section
        ).all()

    return render_template(
        "student_detail.html",
        student=student,
        marks=marks,
        summary=summary,
        prediction=prediction,
        attendance_pct=attendance_pct,
        subjects=subjects
    )

@app.route("/mark-student-attendance", methods=["POST"])
@role_required("staff")  # Only staff can mark attendance - admin/hod/advisor cannot
def mark_student_attendance():
    # Additional role validation - ensure only staff can access
    user = current_user()
    if user.role != "staff":
        flash("Unauthorized: Only staff can mark student attendance")
        return redirect(url_for("home"))
    
    student_id = int(request.form["student_id"])
    subject_id = request.form.get("subject_id", type=int)
    attendance_date = datetime.strptime(request.form["attendance_date"], "%Y-%m-%d").date()
    period = request.form.get("period", type=int)
    status = request.form["status"].strip()

    existing = StudentAttendance.query.filter_by(
        student_id=student_id,
        subject_id=subject_id,
        attendance_date=attendance_date,
        period=period
    ).first()

    if existing:
        existing.status = status
        existing.marked_by = session["id"]
    else:
        db.session.add(StudentAttendance(
            student_id=student_id,
            subject_id=subject_id,
            attendance_date=attendance_date,
            period=period,
            status=status,
            marked_by=session["id"]
        ))

    if status == "Absent":
        send_parent_absence_alert(student_id, attendance_date, period)

    send_low_attendance_alert(student_id)
    db.session.commit()

    flash("Student attendance updated successfully")
    return redirect(url_for("student_detail", student_id=student_id))


# =========================================================
# REPORTS
# =========================================================

@app.route("/attendance-report")
@role_required("admin", "hod")
def attendance_report():
    viewer = current_user()
    query = Attendance.query.join(User, Attendance.user_id == User.id)

    if viewer.role == "hod":
        query = query.filter(User.department_id == viewer.department_id)

    staff_id = request.args.get("staff_id", type=int)
    report_date = request.args.get("report_date")
    month = request.args.get("month")
    export_type = request.args.get("export")

    if staff_id:
        query = query.filter(Attendance.user_id == staff_id)

    if report_date:
        dt = datetime.strptime(report_date, "%Y-%m-%d").date()
        query = query.filter(Attendance.attendance_date == dt)

    if month:
        y, m = month.split("-")
        query = query.filter(db.extract("year", Attendance.attendance_date) == int(y))
        query = query.filter(db.extract("month", Attendance.attendance_date) == int(m))

    rows = query.order_by(Attendance.attendance_date.desc()).all()

    summary_map = {}
    for row in rows:
        staff_name = row.user.full_name
        if row.user_id not in summary_map:
            summary_map[row.user_id] = {
                "Staff": staff_name,
                "Working Days": 0,
                "Present": 0,
                "Late": 0,
                "Absent": 0,
                "Attendance %": 0,
                "Face Verified": 0
            }

        summary_map[row.user_id]["Working Days"] += 1
        if row.status == "Present":
            summary_map[row.user_id]["Present"] += 1
        elif row.status == "Late":
            summary_map[row.user_id]["Late"] += 1
        elif row.status == "Absent":
            summary_map[row.user_id]["Absent"] += 1

        if row.face_verified:
            summary_map[row.user_id]["Face Verified"] += 1

    summary_rows = []
    for value in summary_map.values():
        wd = value["Working Days"]
        attended = value["Present"] + value["Late"]
        value["Attendance %"] = round((attended / wd) * 100, 2) if wd else 0
        summary_rows.append(value)

    if export_type == "excel":
        return export_excel_rows(summary_rows, "staff_attendance_report.xlsx")

    if export_type == "pdf":
        return export_pdf_rows("Staff Attendance Report", summary_rows, "staff_attendance_report.pdf")

    return render_template(
        "staff_attendance_report.html",
        summary_rows=summary_rows,
        records=rows
    )


# =========================================================
# SEARCH / EXPORT / NOTIFICATIONS
# =========================================================

@app.route("/search")
@role_required("admin", "staff", "hod", "advisor")
def search():
    import re
    
    # Get raw query
    query = request.args.get("q", "").strip()
    
    # Remove punctuation
    query_clean = re.sub(r'[^\w\s]', '', query)
    
    # Lowercase for search
    query_lower = query_clean.lower()
    
    # Title case for display
    search_query = query_clean.title()
    
    from_date = request.args.get("from_date", "")
    to_date = request.args.get("to_date", "")
    user = current_user()

    students = []
    staffs = []

    if query_lower:
        scoped = users_for_scope(user)
        
        # Split into words for partial matching
        words = query_lower.split()
        
        for item in scoped:
            hay = f"{item.full_name} {item.username} {item.reg_no or ''} {item.staff_code or ''}".lower()
            
            # Check for matches: full query, first word, or first two words
            match = False
            
            # Full match
            if query_lower in hay:
                match = True
            # First word match
            elif len(words) >= 1 and words[0] in hay.split()[0] if hay.split() else False:
                match = True
            # First two words match
            elif len(words) >= 2:
                first_two = f"{words[0]} {words[1]}"
                if first_two in hay:
                    match = True
            
            if match:
                if item.role == "student":
                    students.append(item)
                elif item.role in ["staff", "hod", "advisor"]:
                    staffs.append(item)

    # Get attendance data for students (for admin/staff/hod)
    student_attendance = {}
    if from_date and to_date:
        try:
            from_dt = datetime.strptime(from_date, "%Y-%m-%d").date()
            to_dt = datetime.strptime(to_date, "%Y-%m-%d").date()
            
            for student in students:
                # Get student attendance in date range
                att_records = StudentAttendance.query.filter(
                    StudentAttendance.student_id == student.id,
                    StudentAttendance.attendance_date >= from_dt,
                    StudentAttendance.attendance_date <= to_dt
                ).all()
                
                present_count = sum(1 for r in att_records if r.status == "Present")
                total_count = len(att_records)
                pct = round((present_count / total_count) * 100, 1) if total_count > 0 else 0
                
                student_attendance[student.id] = {
                    "present": present_count,
                    "total": total_count,
                    "percentage": pct,
                    "records": att_records[:10]  # Limit to 10 records for display
                }
        except ValueError:
            pass  # Invalid date format, skip attendance

    # Get attendance data for staff (for admin/hod)
    staff_attendance = {}
    if from_date and to_date and user.role in ["admin", "hod"]:
        try:
            from_dt = datetime.strptime(from_date, "%Y-%m-%d").date()
            to_dt = datetime.strptime(to_date, "%Y-%m-%d").date()
            
            for staff in staffs:
                # Get staff login attendance in date range
                att_records = Attendance.query.filter(
                    Attendance.user_id == staff.id,
                    Attendance.attendance_date >= from_dt,
                    Attendance.attendance_date <= to_dt
                ).all()
                
                present_count = sum(1 for r in att_records if r.status == "Present")
                total_count = len(att_records)
                pct = round((present_count / total_count) * 100, 1) if total_count > 0 else 0
                
                staff_attendance[staff.id] = {
                    "present": present_count,
                    "total": total_count,
                    "percentage": pct,
                    "records": att_records[:10]  # Limit to 10 records for display
                }
        except ValueError:
            pass  # Invalid date format, skip attendance

    return render_template(
        "search_results.html", 
        students=students, 
        staffs=staffs, 
        keyword=search_query,
        from_date=from_date,
        to_date=to_date,
        student_attendance=student_attendance,
        staff_attendance=staff_attendance
    )

@app.route("/export-users")
@role_required("hod", "advisor")
def export_users():
    viewer = current_user()
    export_type = request.args.get("type", "pdf")

    rows = []
    for user in users_for_scope(viewer):
        rows.append({
            "Name": user.full_name,
            "Role": user.role,
            "Department": user.department.code if user.department else "",
            "Year": user.year or "",
            "Section": user.section or "",
            "Register / Staff Code": user.reg_no or user.staff_code or ""
        })

    if export_type == "excel":
        return export_excel_rows(rows, "users_export.xlsx")

    return export_pdf_rows("User Export", rows, "users_export.pdf")

@app.route("/notifications")
@role_required("admin", "staff", "student", "hod", "advisor", "parent")
def notifications_page():
    user = current_user()
    notifications = Notification.query.filter_by(user_id=user.id).order_by(Notification.created_at.desc()).all()
    return render_template("notifications.html", notifications=notifications)

@app.route("/notifications/read/<int:notif_id>")
@role_required("admin", "staff", "student", "hod", "advisor", "parent")
def read_notification(notif_id):
    notif = db.session.get(Notification, notif_id)
    if not notif:
        flash("Notification not found")
        return redirect(url_for("notifications_page"))

    if notif.user_id != session["id"]:
        flash("Unauthorized access")
        return redirect(url_for("notifications_page"))

    notif.is_read = True
    db.session.commit()
    return redirect(url_for("notifications_page"))


# =========================================================
# INIT / ERROR / RUN
# =========================================================

@app.route("/init-admin")
def init_admin():
    existing = User.query.filter_by(username="admin").first()
    if existing:
        return "Admin already exists"

    admin_user = User(
        full_name="Administrator",
        username="admin",
        password_hash=generate_password_hash("admin123"),
        role="admin"
    )
    db.session.add(admin_user)
    db.session.commit()
    return "Admin created: admin / admin123"

@app.errorhandler(404)
def page_not_found(error):
    return "<h2>404 - Page Not Found</h2>", 404

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
