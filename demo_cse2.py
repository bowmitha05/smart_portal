"""
Demo data for CSE Year 2 Section A - Timetable Generation
Run this before your final review presentation
"""
from app import app, db, Department, User, Subject, SubjectAssignment
from werkzeug.security import generate_password_hash

with app.app_context():
    # Get CSE department
    cse = Department.query.filter_by(code='CSE').first()
    if not cse:
        print("CSE department not found. Run seed.py first!")
        exit(1)

    # Create staff for Year 2
    staff_data = [
        {'username': 'prof_ds', 'name': 'Dr. Data Structures', 'password': 'staff123'},
        {'username': 'prof_dbms', 'name': 'Mr. Database', 'password': 'staff123'},
        {'username': 'prof_os', 'name': 'Dr. Operating Systems', 'password': 'staff123'},
        {'username': 'prof_coa', 'name': 'Mr. Computer Architecture', 'password': 'staff123'},
        {'username': 'prof_dm', 'name': 'Dr. Discrete Mathematics', 'password': 'staff123'},
        {'username': 'prof_se', 'name': 'Mr. Software Engineering', 'password': 'staff123'},
    ]

    staff_members = []
    for s in staff_data:
        existing = User.query.filter_by(username=s['username']).first()
        if not existing:
            staff = User(
                full_name=s['name'],
                username=s['username'],
                password_hash=generate_password_hash(s['password']),
                role='staff',
                department_id=cse.id,
                section=None,
                reg_no=None
            )
            db.session.add(staff)
            db.session.flush()
            staff_members.append(staff)
            print(f"Created: {s['username']}")
        else:
            staff_members.append(existing)
            print(f"Exists: {s['username']}")

    db.session.commit()

    # Create subjects for CSE Year 2 Section A (Semester 3 & 4)
    subjects_data = [
        {'code': 'CSE201', 'name': 'Data Structures', 'credits': 4, 'semester': 3},
        {'code': 'CSE202', 'name': 'Database Management Systems', 'credits': 4, 'semester': 3},
        {'code': 'CSE203', 'name': 'Operating Systems', 'credits': 3, 'semester': 3},
        {'code': 'CSE204', 'name': 'Computer Organization & Architecture', 'credits': 3, 'semester': 3},
        {'code': 'CSE205', 'name': 'Discrete Mathematics', 'credits': 4, 'semester': 3},
        {'code': 'CSE206', 'name': 'Software Engineering', 'credits': 3, 'semester': 4},
    ]

    subjects = []
    for sub in subjects_data:
        existing = Subject.query.filter_by(code=sub['code']).first()
        if not existing:
            subject = Subject(
                code=sub['code'],
                name=sub['name'],
                credits=sub['credits'],
                department_id=cse.id,
                year=2,
                semester_no=sub['semester'],
                section='A'
            )
            db.session.add(subject)
            db.session.flush()
            subjects.append(subject)
            print(f"Created: {sub['code']} - {sub['name']}")
        else:
            subjects.append(existing)
            print(f"Exists: {sub['code']}")

    db.session.commit()

    # Assign subjects to staff
    assignments = [
        (0, 0),  # Data Structures -> prof_ds
        (1, 1),  # DBMS -> prof_dbms
        (2, 2),  # OS -> prof_os
        (3, 3),  # COA -> prof_coa
        (4, 4),  # Discrete Maths -> prof_dm
        (5, 5),  # SE -> prof_se
    ]

    for sub_idx, staff_idx in assignments:
        subject = subjects[sub_idx]
        staff_member = staff_members[staff_idx]

        existing = SubjectAssignment.query.filter_by(
            subject_id=subject.id,
            staff_id=staff_member.id
        ).first()

        if not existing:
            assignment = SubjectAssignment(
                subject_id=subject.id,
                staff_id=staff_member.id
            )
            db.session.add(assignment)
            print(f"Assigned: {subject.code} -> {staff_member.username}")
        else:
            print(f"Already assigned: {subject.code} -> {staff_member.username}")

    db.session.commit()

    print("\n" + "="*50)
    print("✅ Demo data ready for CSE Year 2 Section A!")
    print("="*50)
    print("\nTo generate timetable:")
    print("1. Login as admin (admin / admin123)")
    print("2. Go to Timetable Generation")
    print("3. Select: CSE, Year 2, Section A")
    print("4. Click Generate Timetable")
    print("\nStaff logins (for reference):")
    for s in staff_data:
        print(f"  {s['username']} / {s['password']}")