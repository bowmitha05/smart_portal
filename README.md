# VV College of Engineering PORTAL

## Features
- Institution style public website
- Public chatbot without login
- Department-wise fees, years, placements, student count
- Admin login
- Staff login with timetable and completed status update
- Student login with marks view
- No signup option
- Admin only creates staff and student access
- Admin can update department info, timetable and marks
- Chatbot reflects updated database details automatically

## Default Login
- Admin Username: admin
- Admin Password: admin123

## Run Steps
1. Create virtual environment
2. Install packages
   pip install -r requirements.txt
3. Seed database
   python seed.py
4. Run app
   python app.py