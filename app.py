from datetime import datetime
import re
import sqlite3

from flask import Flask, jsonify, render_template, request, session


app = Flask(__name__)
app.secret_key = "change-this-secret-key"

DATABASE = "leads.db"


# Course information used by the simple AI response logic.
COURSES = {
    "python": {
        "name": "Python",
        "fees": "Rs. 15,000",
        "duration": "3 months",
        "next_batch": "15 May 2026",
        "placement": "Placement support includes resume preparation, interview practice, and job updates after course completion.",
        "description": "Python covers programming basics, OOP, file handling, Flask, and mini projects.",
    },
    "data science": {
        "name": "Data Science",
        "fees": "Rs. 35,000",
        "duration": "6 months",
        "next_batch": "20 May 2026",
        "placement": "Placement support includes portfolio projects, resume preparation, mock interviews, and job updates.",
        "description": "Data Science covers Python, statistics, machine learning, data visualization, and projects.",
    },
}

GREETINGS = {"hi", "hello", "hey", "hii", "hiii", "good morning", "good evening"}
YES_WORDS = {"yes", "y", "yeah", "yep", "ok", "okay", "sure", "correct", "right"}
NO_WORDS = {"no", "n", "nope", "wrong"}
THANKS_AND_CLOSINGS = {
    "ok",
    "okay",
    "k",
    "thanks",
    "thank you",
    "thankyou",
    "no",
    "no thanks",
    "nothing",
    "thats all",
    "that's all",
    "bye",
    "goodbye",
}
FOLLOW_UP_MESSAGE = "Our counsellor will contact you soon."


def get_db_connection():
    """Open a SQLite connection and allow column-style row access."""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create or update the leads table if it does not already exist."""
    conn = get_db_connection()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            course TEXT,
            phone TEXT,
            batch_preferred TEXT,
            timestamp TEXT NOT NULL
        )
        """
    )

    columns = {
        row["name"]
        for row in conn.execute("PRAGMA table_info(leads)").fetchall()
    }
    required_columns = {"id", "name", "course", "phone", "batch_preferred", "timestamp"}
    if columns != required_columns:
        conn.execute(
            """
            CREATE TABLE leads_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                course TEXT,
                phone TEXT,
                batch_preferred TEXT,
                timestamp TEXT NOT NULL
            )
            """
        )

        copy_columns = [column for column in ["id", "name", "course", "phone", "timestamp"] if column in columns]
        if copy_columns:
            select_values = ", ".join(copy_columns)
            insert_columns = ", ".join(copy_columns)
            conn.execute(
                f"""
                INSERT INTO leads_new ({insert_columns})
                SELECT {select_values}
                FROM leads
                """
            )

        conn.execute("DROP TABLE leads")
        conn.execute("ALTER TABLE leads_new RENAME TO leads")

    conn.commit()
    conn.close()


def normalize_message(message):
    """Convert user input into a cleaner lowercase string."""
    return re.sub(r"\s+", " ", message.lower()).strip()


def find_course(message):
    """Detect clear course interest from course names."""
    text = normalize_message(message)

    if re.search(r"\bpython\b", text):
        return "python"

    if re.search(r"\b(data science|datascience)\b", text):
        return "data science"

    return None


def suggest_course(message):
    """Suggest a course for short forms and common spelling mistakes."""
    text = normalize_message(message)

    if re.search(r"\b(py|pytho|pyton|python+|pythn|pyhton)\b", text):
        return "python"

    if re.search(r"\b(data sci|datasci|data scince|data scienc|ds|science)\b", text):
        return "data science"

    return None


def detect_intent(message):
    """Detect the user's intent with beginner-friendly keyword matching."""
    text = normalize_message(message)

    if text in GREETINGS:
        return "greeting"

    if text in THANKS_AND_CLOSINGS:
        return "closing"

    if any(word in text for word in ["fee", "fees", "cost", "price"]):
        return "fees"

    if any(word in text for word in ["duration", "time", "month", "long"]):
        return "duration"

    if any(word in text for word in ["placement", "job", "jobs", "career", "interview"]):
        return "placement"

    if any(word in text for word in ["batch", "batches", "start", "starting", "next"]):
        return "batch"

    if find_course(text) or suggest_course(text) or any(word in text for word in ["course", "syllabus", "learn", "details"]):
        return "course"

    return "unknown"


def extract_name(message, allow_plain_name=False):
    """Extract the student's name from a sentence or a direct name reply."""
    text = message.strip()
    name_patterns = [
        r"\bmy name is ([a-zA-Z ]+)",
        r"\bname is ([a-zA-Z ]+)",
        r"\bthis is ([a-zA-Z ]+)",
        r"\bi am ([a-zA-Z ]+)",
        r"\bi'm ([a-zA-Z ]+)",
    ]

    for pattern in name_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            possible_name = clean_name(match.group(1))
            if possible_name:
                return possible_name

    if allow_plain_name:
        return clean_name(text)

    return None


def clean_name(value):
    """Validate and format a simple student name."""
    cleaned = re.sub(r"[^a-zA-Z ]", "", value).strip()
    lowered = normalize_message(cleaned)

    blocked_words = {
        "course",
        "fees",
        "fee",
        "duration",
        "placement",
        "batch",
        "phone",
        "python",
        "py",
        "data science",
        "datascience",
    }

    if not cleaned or lowered in GREETINGS or lowered in blocked_words:
        return None

    if re.fullmatch(r"[a-zA-Z][a-zA-Z ]{2,39}", cleaned):
        return cleaned.title()

    return None


def extract_phone(message):
    """Extract a simple Indian mobile number from user input."""
    match = re.search(r"(?:\+91[\s-]?)?[6-9]\d[\d\s-]{8,12}", message)
    if not match:
        return None

    digits = re.sub(r"\D", "", match.group(0))
    if digits.startswith("91") and len(digits) == 12:
        digits = digits[2:]

    if re.fullmatch(r"[6-9]\d{9}", digits):
        return digits

    return None


def get_batch_preferred(course):
    """Return the default preferred batch for a selected course."""
    if course in COURSES:
        return COURSES[course]["next_batch"]
    return None


def generate_response(message):
    """Generate a bot reply and update the Flask session."""
    name = session.get("name")
    course = session.get("course")
    phone = session.get("phone")
    pending_course = session.get("pending_course")

    intent = detect_intent(message)
    detected_course = find_course(message)
    suggested_course = suggest_course(message)
    detected_phone = extract_phone(message)
    detected_name = extract_name(
        message,
        allow_plain_name=not name and not detected_course and not suggested_course and not detected_phone and intent != "greeting",
    )
    new_name_captured = False
    new_course_captured = False
    new_phone_captured = False
    text = normalize_message(message)

    if pending_course:
        if text in YES_WORDS:
            course = pending_course
            session["course"] = course
            session["batch_preferred"] = get_batch_preferred(course)
            session.pop("pending_course", None)
            new_course_captured = True
        elif text in NO_WORDS:
            session.pop("pending_course", None)
            if name:
                return f"No problem, {name}. Which course are you interested in: Python or Data Science?"
            return "No problem. Which course are you interested in: Python or Data Science?"
        elif detected_course:
            course = detected_course
            session["course"] = course
            session["batch_preferred"] = get_batch_preferred(course)
            session.pop("pending_course", None)
            new_course_captured = True
        elif suggested_course:
            pending_course = suggested_course
            session["pending_course"] = pending_course
            return f"Do you mean {COURSES[pending_course]['name']}?"
        else:
            return f"Please reply yes or no. Do you mean {COURSES[pending_course]['name']}?"

    if detected_name:
        name = detected_name
        session["name"] = name
        new_name_captured = True

    if detected_course:
        course = detected_course
        session["course"] = course
        session["batch_preferred"] = get_batch_preferred(course)
        new_course_captured = True
    elif suggested_course:
        session["pending_course"] = suggested_course
        return f"Do you mean {COURSES[suggested_course]['name']}?"

    if detected_phone:
        phone = detected_phone
        session["phone"] = phone
        new_phone_captured = True

    if not name:
        if course:
            return f"Great choice! May I know your name for the {COURSES[course]['name']} enquiry?"
        return "Welcome to ABC Institute! May I know your name?"

    if not course:
        return f"Thanks, {name}. Which course are you interested in: Python or Data Science?"

    course_info = COURSES[course]

    if not phone:
        if re.search(r"\d", message):
            return "Please enter a correct 10 digit phone number."
        return f"Thanks, {name}. Please share your phone number so our counsellor can contact you about {course_info['name']}."

    if new_phone_captured:
        return (
            f"Thank you, {name}. Your phone number has been saved. "
            f"You can ask about fees, duration, placements, next batches, or course details. {FOLLOW_UP_MESSAGE}"
        )

    if new_name_captured or new_course_captured:
        return (
            f"Thanks, {name}. You selected {course_info['name']}. "
            "Please share your phone number so our counsellor can contact you."
        )

    if intent == "fees":
        return f"The fees for {course_info['name']} is {course_info['fees']}."

    if intent == "duration":
        return f"The duration of {course_info['name']} is {course_info['duration']}."

    if intent == "placement":
        return f"For {course_info['name']}, {course_info['placement']}"

    if intent == "batch":
        return f"The next batch for {course_info['name']} starts on {course_info['next_batch']}."

    if intent == "course":
        return (
            f"{course_info['name']} is a good choice, {name}. "
            f"{course_info['description']} Fees: {course_info['fees']}. "
            f"Duration: {course_info['duration']}. Next batch: {course_info['next_batch']}. "
            f"{course_info['placement']}"
        )

    if intent == "greeting":
        return f"Hello {name}! You can ask about fees, duration, placements, next batches, or course details for {course_info['name']}."

    if intent == "closing":
        return f"Thank you, {name}. Our counsellor will contact you soon. Have a great day!"

    return (
        f"I can help with fees, duration, placements, next batches, and course details for {course_info['name']}. "
        "Please ask what you would like to know."
    )


def save_lead(name, course, phone, batch_preferred):
    """Store one clean lead record with only essential enquiry details."""
    if not (name and course and phone):
        return

    conn = get_db_connection()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lead_id = session.get("lead_id")

    if lead_id:
        conn.execute(
            """
            UPDATE leads
            SET name = ?, course = ?, phone = ?, batch_preferred = ?, timestamp = ?
            WHERE id = ?
            """,
            (name, course, phone, batch_preferred or "Not selected", timestamp, lead_id),
        )
    else:
        cursor = conn.execute(
            """
            INSERT INTO leads (name, course, phone, batch_preferred, timestamp)
            VALUES (?, ?, ?, ?, ?)
            """,
            (name, course, phone, batch_preferred or "Not selected", timestamp),
        )
        session["lead_id"] = cursor.lastrowid

    conn.commit()
    conn.close()


@app.route("/")
def index():
    """Show a fresh chat page."""
    session.clear()
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    """Receive a message, process it, save it, and return a bot reply."""
    data = request.get_json()
    user_message = data.get("message", "").strip() if data else ""

    if not user_message:
        return jsonify({"response": "Please type a message."})

    bot_response = generate_response(user_message)
    save_lead(
        session.get("name"),
        session.get("course"),
        session.get("phone"),
        session.get("batch_preferred"),
    )

    return jsonify({"response": bot_response})


@app.route("/admin")
def admin():
    """Show all enquiries, newest first."""
    conn = get_db_connection()
    leads = conn.execute("SELECT * FROM leads ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("admin.html", leads=leads)


init_db()


if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)
