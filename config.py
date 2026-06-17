import os
from dotenv import load_dotenv

# Load .env file if present
load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # ===============================
    # BASIC CONFIG
    # ===============================
    SECRET_KEY = os.getenv("SECRET_KEY", "vv-secret-key-2026")

    # ===============================
    # DATABASE CONFIG
    # ===============================
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{os.path.join(BASE_DIR, 'college.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # ===============================
    # MAIL CONFIG (FOR ALERTS)
    # ===============================
    MAIL_SERVER = os.getenv("MAIL_SERVER", "smtp.gmail.com")
    MAIL_PORT = int(os.getenv("MAIL_PORT", 587))
    MAIL_USE_TLS = True
    MAIL_USE_SSL = False

    MAIL_USERNAME = os.getenv("MAIL_USERNAME")  # your email
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD")  # app password

    MAIL_DEFAULT_SENDER = os.getenv(
        "MAIL_DEFAULT_SENDER",
        "VV College <noreply@vv.com>"
    )

    # ===============================
    # ATTENDANCE SETTINGS
    # ===============================
    ATTENDANCE_CUTOFF_TIME = os.getenv("ATTENDANCE_CUTOFF_TIME", "09:15")

    # ===============================
    # GPA / ACADEMIC SETTINGS
    # ===============================
    MAX_CGPA = 10.0

    # Classification rules
    DISTINCTION_CGPA = 7.5
    FIRST_CLASS_CGPA = 6.0

    # ===============================
    # PREDICTIVE ANALYSIS THRESHOLDS
    # ===============================
    ATTENDANCE_THRESHOLD = 75
    INTERNAL_MARK_THRESHOLD = 50
    GPA_THRESHOLD = 6.0

    # ===============================
    # EXPORT SETTINGS
    # ===============================
    EXPORT_FOLDER = os.path.join(BASE_DIR, "exports")

    # ===============================
    # UPLOAD SETTINGS (future use)
    # ===============================
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB

    # ===============================
    # SECURITY (optional future use)
    # ===============================
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"