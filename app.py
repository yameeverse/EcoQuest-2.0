import os
import sqlite3
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, flash, session, g
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key-before-deployment")
DATABASE = os.path.join(app.root_path, "ecoquest.db")
POINTS_PER_BOTTLE = 10
POINTS_PER_CORRECT_ANSWER = 10

QUIZ_QUESTIONS = [
{
"question": "What should you do with an empty plastic bottle?",
"options": [
"Throw it into a river",
"Recycle it properly",
"Burn it",
"Leave it on the road"
],
"answer": 1
},
{
"question": "Which of these is a renewable energy source?",
"options": [
"Coal",
"Diesel",
"Solar energy",
"Natural gas"
],
"answer": 2
},
{
"question": "Which bin is generally appropriate for clean recyclable plastic bottles?",
"options": [
"Recycling bin",
"Food waste bin",
"Hazardous waste bin",
"General waste bin"
],
"answer": 0
},
{
"question": "What is one major cause of climate change?",
"options": [
"Planting trees",
"Using reusable bags",
"Walking short distances",
"Burning fossil fuels"
],
"answer": 3
},
{
"question": "Which action helps conserve water?",
"options": [
"Leaving the tap running",
"Fixing leaking faucets",
"Washing one item at a time with running water",
"Pouring clean water away"
],
"answer": 1
},
{
"question": "What do plants absorb from the atmosphere during photosynthesis?",
"options": [
"Oxygen",
"Helium",
"Carbon dioxide",
"Hydrogen"
],
"answer": 2
},
{
"question": "Which item is reusable?",
"options": [
"A disposable plastic straw",
"A single-use plastic spoon",
"A candy wrapper",
"A refillable water bottle"
],
"answer": 3
},
{
"question": "What is composting?",
"options": [
"Turning suitable organic waste into a useful soil amendment",
"Burning all household waste",
"Dumping rubbish into the ocean",
"Mixing batteries with food scraps"
],
"answer": 0
},
{
"question": "Which of these helps protect ocean animals?",
"options": [
"Throwing plastic into the sea",
"Reducing plastic pollution",
"Leaving fishing nets in the water",
"Pouring oil into drains"
],
"answer": 1
},
{
"question": "What is biodiversity?",
"options": [
"The amount of plastic produced",
"The temperature of one city",
"The variety of living things",
"The number of buildings in a town"
],
"answer": 2
}
]

LEVELS = [
{"level": 1, "title": "Eco Seedling", "points": 0, "icon": "🌱"},
{"level": 2, "title": "Nature Explorer", "points": 100, "icon": "🌿"},
{"level": 3, "title": "Green Learner", "points": 250, "icon": "🍃"},
{"level": 4, "title": "Recycling Rookie", "points": 500, "icon": "♻️"},
{"level": 5, "title": "Forest Friend", "points": 800, "icon": "🌳"},
{"level": 6, "title": "Earth Protector", "points": 1200, "icon": "🌎"},
{"level": 7, "title": "Ocean Guardian", "points": 1700, "icon": "🌊"},
{"level": 8, "title": "Wildlife Defender", "points": 2300, "icon": "🐾"},
{"level": 9, "title": "Planet Champion", "points": 3000, "icon": "🌍"},
{"level": 10, "title": "Eco Legend", "points": 4000, "icon": "👑"},
]

def get_level(points):
    current_level = LEVELS[0]


    for level in LEVELS:
        if points >= level["points"]:
            current_level = level
        else:
            break

    next_level = None

    for level in LEVELS:
        if level["level"] == current_level["level"] + 1:
            next_level = level
            break

    if next_level:
        points_into_level = points - current_level["points"]
        points_needed = next_level["points"] - current_level["points"]
        progress = int(points_into_level / points_needed * 100)
        points_to_next = next_level["points"] - points
    else:
        progress = 100
        points_to_next = 0

    return {
        "level": current_level["level"],
        "title": current_level["title"],
        "icon": current_level["icon"],
        "points": points,
        "next_level": next_level,
        "progress": min(progress, 100),
        "points_to_next": points_to_next,
        "is_max_level": next_level is None,
    }


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    with app.app_context():
        db = get_db()
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                full_name TEXT NOT NULL,
                password TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'student',
                points INTEGER NOT NULL DEFAULT 0,
                bottles_collected INTEGER NOT NULL DEFAULT 0
            )
        """)

        columns = {
            row["name"]
            for row in db.execute("PRAGMA table_info(users)").fetchall()
        }
        if "student_id" not in columns:
            db.execute("ALTER TABLE users ADD COLUMN student_id TEXT")
        if "email" not in columns:
            db.execute("ALTER TABLE users ADD COLUMN email TEXT")

        db.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS idx_users_student_id
            ON users(student_id)
        """)
        db.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email
            ON users(email)
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS collections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                bottle_count INTEGER NOT NULL,
                location TEXT NOT NULL,
                notes TEXT,
                status TEXT NOT NULL DEFAULT 'Pending',
                points_awarded INTEGER NOT NULL DEFAULT 0,
                submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS quiz_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                score INTEGER NOT NULL,
                total_questions INTEGER NOT NULL,
                completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)
        
        db.execute("""
            CREATE TABLE IF NOT EXISTS bottle_scans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                points_awarded INTEGER NOT NULL DEFAULT 10,
                scanned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)

        admin_password = os.environ.get("ADMIN_PASSWORD")

        admin_user = db.execute(
            "SELECT id FROM users WHERE username = ?", ("ADMIN",)
        ).fetchone()

        if admin_user is None and admin_password:
            db.execute("""
                INSERT INTO users (username, full_name, password, role, student_id)
                VALUES (?, ?, ?, ?, ?)
            """, (
                "ADMIN",
                "EcoQuest Administrator",
                generate_password_hash(admin_password),
                "admin",
                "ADMIN",
            ))
        db.commit()


@app.before_request
def load_current_user():
    user_id = session.get("user_id")
    if user_id is None:
        g.current_user = None
        return
    g.current_user = get_db().execute(
        "SELECT * FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    if g.current_user is None:
        session.clear()


@app.context_processor
def inject_current_user():
    return {"current_user": g.get("current_user")}


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped_view


def admin_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        if session.get("role") != "admin":
            flash("You are not authorized to access that page.", "danger")
            return redirect(url_for("dashboard"))
        return view(*args, **kwargs)
    return wrapped_view


@app.route("/")
def index():
    db = get_db()
    total_students = db.execute(
        "SELECT COUNT(*) AS total FROM users WHERE role = 'student'"
    ).fetchone()["total"]
    total_bottles = db.execute(
        "SELECT COALESCE(SUM(bottles_collected), 0) AS total FROM users WHERE role = 'student'"
    ).fetchone()["total"]
    total_points = db.execute(
        "SELECT COALESCE(SUM(points), 0) AS total FROM users WHERE role = 'student'"
    ).fetchone()["total"]
    return render_template(
        "index.html",
        total_students=total_students,
        total_bottles=total_bottles,
        total_points=total_points,
    )


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        student_id = request.form.get("student_id", "").strip()
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        form_data = {"student_id": student_id, "name": name, "email": email}

        if not all((student_id, name, email, password, confirm_password)):
            flash("Please complete all fields.", "danger")
            return render_template("register.html", form_data=form_data)
        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template("register.html", form_data=form_data)
        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "danger")
            return render_template("register.html", form_data=form_data)

        db = get_db()
        existing_user = db.execute("""
            SELECT id FROM users
            WHERE student_id = ? OR email = ? OR username = ?
        """, (student_id, email, student_id)).fetchone()
        if existing_user:
            flash("Student ID or email already registered.", "danger")
            return render_template("register.html", form_data=form_data)

        try:
            db.execute("""
                INSERT INTO users (username, student_id, full_name, email, password, role)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                student_id, student_id, name, email,
                generate_password_hash(password), "student",
            ))
            db.commit()
        except sqlite3.IntegrityError:
            db.rollback()
            flash("Student ID or email already registered.", "danger")
            return render_template("register.html", form_data=form_data)

        flash("Registration successful! You can now log in.", "success")
        return redirect(url_for("login"))
    return render_template("register.html", form_data={})


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        identifier = request.form.get("identifier", "").strip()
        password = request.form.get("password", "")
        user = get_db().execute("""
            SELECT * FROM users
            WHERE username = ? OR student_id = ? OR email = ?
        """, (identifier, identifier, identifier.lower())).fetchone()

        if user is None or not check_password_hash(user["password"], password):
            flash("Incorrect Student ID, email, or password.", "danger")
            return render_template("login.html")

        session.clear()
        session["user_id"] = user["id"]
        session["username"] = user["username"]
        session["full_name"] = user["full_name"]
        session["role"] = user["role"]
        flash(f"Welcome, {user['full_name']}!", "success")
        if user["role"] == "admin":
            return redirect(url_for("admin"))
        return redirect(url_for("dashboard"))
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("index"))


@app.route("/dashboard")
@login_required
def dashboard():
    if session.get("role") == "admin":
        return redirect(url_for("admin"))
    db = get_db()
    user = db.execute(
        "SELECT * FROM users WHERE id = ?", (session["user_id"],)
    ).fetchone()
    if user is None:
        session.clear()
        flash("Your account could not be found. Please log in again.", "danger")
        return redirect(url_for("login"))

    recent_collections = db.execute("""
        SELECT * FROM collections
        WHERE user_id = ?
        ORDER BY submitted_at DESC
        LIMIT 5
    """, (user["id"],)).fetchall()
    approved_count = db.execute("""
        SELECT COALESCE(SUM(bottle_count), 0) AS total
        FROM collections
        WHERE user_id = ? AND status = 'Approved'
    """, (user["id"],)).fetchone()["total"]
    pending_count = db.execute("""
        SELECT COUNT(*) AS total
        FROM collections
        WHERE user_id = ? AND status = 'Pending'
    """, (user["id"],)).fetchone()["total"]
    rank = db.execute("""
        SELECT COUNT(*) + 1 AS rank
        FROM users
        WHERE role = 'student' AND points > ?
    """, (user["points"],)).fetchone()["rank"]
    level_info = get_level(user["points"])
    
    return render_template(
        "dashboard.html",
        user=user,
        recent_collections=recent_collections,
        approved_count=approved_count,
        pending_count=pending_count,
        rank=rank,
        level_info=level_info,
)


@app.route("/collection", methods=["GET", "POST"])
@login_required
def collection():
    if session.get("role") == "admin":
        return redirect(url_for("admin"))
    if request.method == "POST":
        bottle_count_text = request.form.get("bottle_count", "").strip()
        location = request.form.get("location", "").strip()
        notes = request.form.get("notes", "").strip()

        if not bottle_count_text or not location:
            flash("Please enter the bottle quantity and collection location.", "danger")
            return render_template("collection.html")
        try:
            bottle_count = int(bottle_count_text)
        except ValueError:
            flash("Bottle quantity must be a whole number.", "danger")
            return render_template("collection.html")
        if bottle_count < 1:
            flash("Bottle quantity must be at least 1.", "danger")
            return render_template("collection.html")
        if bottle_count > 10000:
            flash("Bottle quantity is too large.", "danger")
            return render_template("collection.html")

        db = get_db()
        db.execute("""
            INSERT INTO collections (user_id, bottle_count, location, notes)
            VALUES (?, ?, ?, ?)
        """, (session["user_id"], bottle_count, location, notes))
        db.commit()
        flash("Collection submitted! Your bottles will count after admin approval.", "success")
        return redirect(url_for("dashboard"))
    return render_template("collection.html")


@app.route("/scanner")
@login_required
def scanner():
    if session.get("role") == "admin":
        return redirect(url_for("admin"))
    return render_template("scanner.html")

@app.route("/scan-bottle", methods=["POST"])
@login_required
def scan_bottle():
    if session.get("role") == "admin":
        return {
            "success": False,
            "message": "Students only."
        }, 403

    data = request.get_json(silent=True) or {}

    try:
        bottle_count = int(data.get("bottle_count", 0))
    except (TypeError, ValueError):
        return {
            "success": False,
            "message": "Invalid bottle count."
        }, 400

    if bottle_count < 1 or bottle_count > 1000:
        return {
            "success": False,
            "message": "Bottle count must be between 1 and 1000."
        }, 400

    points_earned = bottle_count * POINTS_PER_BOTTLE
    db = get_db()

    try:
        db.execute("BEGIN IMMEDIATE")

        user = db.execute(
            "SELECT id FROM users WHERE id = ? AND role = 'student'",
            (session["user_id"],)
        ).fetchone()

        if user is None:
            db.rollback()
            return {
                "success": False,
                "message": "Student account not found."
            }, 404

        # Record each bottle in the scan history.
        for _ in range(bottle_count):
            db.execute("""
                INSERT INTO bottle_scans (user_id, points_awarded)
                VALUES (?, ?)
            """, (
                session["user_id"],
                POINTS_PER_BOTTLE
            ))

        # Credit the points and bottle count to the student.
        db.execute("""
            UPDATE users
            SET points = points + ?,
                bottles_collected = bottles_collected + ?
            WHERE id = ? AND role = 'student'
        """, (
            points_earned,
            bottle_count,
            session["user_id"]
        ))

        db.commit()

    except sqlite3.Error:
        db.rollback()

        return {
            "success": False,
            "message": "Could not save your scan. Please try again."
        }, 500

    return {
        "success": True,
        "message": "Scan saved successfully.",
        "bottle_count": bottle_count,
        "points_awarded": points_earned
    }
    
@app.route("/leaderboard")
def leaderboard():
    leaders = get_db().execute("""
        SELECT
            username,
            full_name AS name,
            points,
            bottles_collected AS bottles
        FROM users
        WHERE role = 'student'
        ORDER BY points DESC, bottles_collected DESC, full_name ASC
        LIMIT 10
    """).fetchall()

    return render_template("leaderboard.html", users=leaders)

@app.route("/badges")
@login_required
def badges():
    if session.get("role") == "admin":
        return redirect(url_for("admin"))

    db = get_db()

    user = db.execute(
        "SELECT * FROM users WHERE id = ?",
        (session["user_id"],)
    ).fetchone()

    if user is None:
        session.clear()
        flash("Your account could not be found. Please log in again.", "danger")
        return redirect(url_for("login"))

    bottles = user["bottles_collected"]
    points = user["points"]

    badge_list = [
        {
            "name": "Eco Seedling",
            "icon": "🌱",
            "category": "RECYCLING",
            "description": "Begin your environmental journey.",
            "requirement": "Create your EcoQuest account.",
            "progress": 1,
            "target": 1,
            "earned": True,
            "rarity": "Common",
            "color": "green"
        },
        {
            "name": "First Recycler",
            "icon": "♻️",
            "category": "RECYCLING",
            "description": "Every great journey starts somewhere.",
            "requirement": "Recycle 1 bottle.",
            "progress": bottles,
            "target": 1,
            "earned": bottles >= 1,
            "rarity": "Common",
            "color": "green"
        },
        {
            "name": "Bottle Buddy",
            "icon": "🧴",
            "category": "RECYCLING",
            "description": "You're building a greener habit!",
            "requirement": "Recycle 10 bottles.",
            "progress": bottles,
            "target": 10,
            "earned": bottles >= 10,
            "rarity": "Common",
            "color": "blue"
        },
        {
            "name": "Nature Nurturer",
            "icon": "🍃",
            "category": "RECYCLING",
            "description": "Your actions help nurture a cleaner planet.",
            "requirement": "Recycle 25 bottles.",
            "progress": bottles,
            "target": 25,
            "earned": bottles >= 25,
            "rarity": "Uncommon",
            "color": "green"
        },
        {
            "name": "Green Guardian",
            "icon": "🌳",
            "category": "RECYCLING",
            "description": "You're becoming a recycling role model.",
            "requirement": "Recycle 50 bottles.",
            "progress": bottles,
            "target": 50,
            "earned": bottles >= 50,
            "rarity": "Rare",
            "color": "green"
        },
        {
            "name": "Earth Defender",
            "icon": "🌎",
            "category": "RECYCLING",
            "description": "A true defender of our planet.",
            "requirement": "Recycle 100 bottles.",
            "progress": bottles,
            "target": 100,
            "earned": bottles >= 100,
            "rarity": "Epic",
            "color": "blue"
        },
        {
            "name": "Point Pioneer",
            "icon": "⭐",
            "category": "POINTS",
            "description": "Your eco-friendly actions are adding up.",
            "requirement": "Earn 100 points.",
            "progress": points,
            "target": 100,
            "earned": points >= 100,
            "rarity": "Uncommon",
            "color": "gold"
        },
        {
            "name": "Eco Enthusiast",
            "icon": "💚",
            "category": "POINTS",
            "description": "Your commitment to sustainability shines.",
            "requirement": "Earn 250 points.",
            "progress": points,
            "target": 250,
            "earned": points >= 250,
            "rarity": "Rare",
            "color": "green"
        },
        {
            "name": "Eco Champion",
            "icon": "🏆",
            "category": "POINTS",
            "description": "You've reached an impressive milestone.",
            "requirement": "Earn 500 points.",
            "progress": points,
            "target": 500,
            "earned": points >= 500,
            "rarity": "Epic",
            "color": "gold"
        },
        {
            "name": "Planet Protector",
            "icon": "👑",
            "category": "POINTS",
            "description": "An extraordinary achievement for the planet!",
            "requirement": "Earn 1,000 points.",
            "progress": points,
            "target": 1000,
            "earned": points >= 1000,
            "rarity": "Legendary",
            "color": "purple"
        }
    ]

    for badge in badge_list:
        badge["progress"] = min(
            badge["progress"],
            badge["target"]
        )
        badge["percentage"] = int(
            badge["progress"] / badge["target"] * 100
        )
        badge["remaining"] = max(
            badge["target"] - badge["progress"],
            0
        )

    earned_count = sum(
        1 for badge in badge_list if badge["earned"]
    )

    completion = int(
        earned_count / len(badge_list) * 100
    )

    return render_template(
        "badges.html",
        user=user,
        badges=badge_list,
        earned_count=earned_count,
        total_badges=len(badge_list),
        completion=completion
    )


@app.route("/quiz", methods=["GET", "POST"])
@login_required
def quiz():
    if session.get("role") == "admin":
        return redirect(url_for("admin"))

    if request.method == "POST":
        score = 0

        for index, question in enumerate(QUIZ_QUESTIONS):
            submitted_answer = request.form.get(f"question_{index}")

            try:
                answer = int(submitted_answer)
            except (TypeError, ValueError):
                answer = -1

            if answer == question["answer"]:
                score += 1

        points_earned = score * POINTS_PER_CORRECT_ANSWER

        db = get_db()

        db.execute("""
            INSERT INTO quiz_results (user_id, score, total_questions)
            VALUES (?, ?, ?)
        """, (session["user_id"], score, len(QUIZ_QUESTIONS)))

        db.execute("""
            UPDATE users
            SET points = points + ?
            WHERE id = ? AND role = 'student'
        """, (points_earned, session["user_id"]))

        db.commit()

        flash(
            f"You scored {score} out of {len(QUIZ_QUESTIONS)} "
            f"and earned {points_earned} points!",
            "success"
        )

        return redirect(url_for("quiz"))

    quiz_history = get_db().execute("""
        SELECT * FROM quiz_results
        WHERE user_id = ?
        ORDER BY completed_at DESC
        LIMIT 5
    """, (session["user_id"],)).fetchall()

    return render_template(
        "quiz.html",
        questions=QUIZ_QUESTIONS,
        quiz_history=quiz_history,
    )


@app.route("/admin")
@admin_required
def admin():
    db = get_db()
    pending_collections = db.execute("""
        SELECT collections.*, users.username, users.full_name
        FROM collections
        JOIN users ON collections.user_id = users.id
        WHERE collections.status = 'Pending'
        ORDER BY collections.submitted_at ASC
    """).fetchall()
    recent_collections = db.execute("""
        SELECT collections.*, users.username, users.full_name
        FROM collections
        JOIN users ON collections.user_id = users.id
        ORDER BY collections.submitted_at DESC
        LIMIT 20
    """).fetchall()
    total_students = db.execute(
        "SELECT COUNT(*) AS total FROM users WHERE role = 'student'"
    ).fetchone()["total"]
    total_pending = db.execute(
        "SELECT COUNT(*) AS total FROM collections WHERE status = 'Pending'"
    ).fetchone()["total"]
    total_approved_bottles = db.execute(
        "SELECT COALESCE(SUM(bottles_collected), 0) AS total FROM users WHERE role = 'student'"
    ).fetchone()["total"]

    return render_template(
        "admin.html",
        pending_collections=pending_collections,
        recent_collections=recent_collections,
        total_students=total_students,
        total_pending=total_pending,
        total_approved_bottles=total_approved_bottles,
    )


@app.route("/admin/collection/<int:collection_id>/<action>", methods=["POST"])
@admin_required
def review_collection(collection_id, action):
    if action not in ("approve", "reject"):
        flash("Invalid collection action.", "danger")
        return redirect(url_for("admin"))

    db = get_db()
    collection_record = db.execute(
        "SELECT * FROM collections WHERE id = ?", (collection_id,)
    ).fetchone()

    if collection_record is None:
        flash("Collection record not found.", "danger")
        return redirect(url_for("admin"))
    if collection_record["status"] != "Pending":
        flash("This collection has already been reviewed.", "warning")
        return redirect(url_for("admin"))

    if action == "approve":
        bottle_count = collection_record["bottle_count"]
        points_earned = bottle_count * POINTS_PER_BOTTLE
        db.execute("""
            UPDATE collections
            SET status = 'Approved', points_awarded = ?
            WHERE id = ?
        """, (points_earned, collection_id))
        db.execute("""
            UPDATE users
            SET points = points + ?,
                bottles_collected = bottles_collected + ?
            WHERE id = ?
        """, (points_earned, bottle_count, collection_record["user_id"]))
        db.commit()
        flash(f"Collection approved! {points_earned} points awarded.", "success")
    else:
        db.execute(
            "UPDATE collections SET status = 'Rejected' WHERE id = ?",
            (collection_id,),
        )
        db.commit()
        flash("Collection rejected.", "warning")

    return redirect(url_for("admin"))


@app.errorhandler(404)
def page_not_found(error):
    return render_template("error.html"), 404


init_db()

if __name__ == "__main__":
    app.run(debug=True)
