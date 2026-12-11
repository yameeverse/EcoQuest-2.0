# ECOQUEST

PROJECT DESCRIPTION
EcoQuest is a student environmental engagement website that encourages
campus bottle collection and recycling through points, badges, and rankings.

TECHNOLOGIES

* Python
* Flask
* SQLite
* HTML
* CSS
* JavaScript

PROJECT FEATURES

1. Student registration
2. Login and logout
3. Student dashboard
4. Bottle collection submissions
5. Administrator approval and rejection
6. Points system
7. Student leaderboard
8. Achievement badges
9. Environmental knowledge quiz
10. SQLite database

INSTALLATION

1. Install Python.

2. Open a terminal in the project folder.

3. Install dependencies using:

   python -m pip install -r requirements.txt

4. Run the application using:

   python app.py

5. Open this address in your browser:

   http://127.0.0.1:5000

DEMONSTRATION ADMIN ACCOUNT
Student ID: ADMIN
Password: Admin123!

SECURITY NOTE
The demonstration administrator password and development secret key must
be changed before deployment. Do not use this development configuration
for a public production website.

DATABASE
The ecoquest.db SQLite database is created automatically when app.py runs.

POINTS
Students receive 10 points per bottle after an administrator approves
their collection submission.

LIMITATIONS
Bottle submissions are reviewed manually. This version does not verify
physical bottle collection, scan bottles with a camera, or implement
automated daily login streaks.
