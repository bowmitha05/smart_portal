from app import app, db, Department, User
from werkzeug.security import generate_password_hash

with app.app_context():
    db.drop_all()
    db.create_all()

    departments = [
        Department(code='CSE', name='Computer Science and Engineering', years=4, annual_fees=85000, total_students=420, placements=310, description='Focused on software, AI and development.'),
        Department(code='ECE', name='Electronics and Communication Engineering', years=4, annual_fees=80000, total_students=360, placements=240, description='Focused on embedded systems and communication.'),
        Department(code='IT', name='Information Technology', years=4, annual_fees=82000, total_students=300, placements=220, description='Focused on software, cloud and networking.'),
        Department(code='AIML', name='Artificial Intelligence and Machine Learning', years=4, annual_fees=95000, total_students=250, placements=170, description='Focused on machine learning and AI systems.'),
        Department(code='AIDS', name='Artificial Intelligence and Data Science', years=4, annual_fees=93000, total_students=230, placements=160, description='Focused on data science and analytics.'),
        Department(code='MBA', name='Master of Business Administration', years=2, annual_fees=70000, total_students=180, placements=120, description='Focused on management and leadership.'),
        Department(code='CYBERSECURITY', name='Cyber Security', years=4, annual_fees=98000, total_students=210, placements=150, description='Focused on ethical hacking and digital security.')
    ]

    for dept in departments:
        db.session.add(dept)

    admin = User(
        full_name='Main Admin',
        username='admin',
        password_hash=generate_password_hash('admin123'),
        role='admin',
        department_id=None,
        section=None,
        reg_no=None
    )

    db.session.add(admin)
    db.session.commit()

    print("Database seeded successfully.")
    print("Admin username: admin")
    print("Admin password: admin123")