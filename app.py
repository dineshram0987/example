import os
import sqlite3
from flask import Flask, request, redirect, url_for, render_template_string, flash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "student-management-dev-key")
DB_PATH = os.environ.get("DB_PATH", "students.db")

PAGE = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Student Management System</title>
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; font-family: Arial, sans-serif; background: #f3f6fb; color: #1f2937; }
    header { background: #173b70; color: white; padding: 25px max(5%, calc((100% - 1100px)/2)); }
    header h1 { margin: 0 0 6px; font-size: 28px; }
    header p { margin: 0; color: #d8e5f8; }
    main { max-width: 1100px; margin: 28px auto; padding: 0 18px; }
    .card { background: white; border-radius: 12px; padding: 22px; margin-bottom: 22px; box-shadow: 0 3px 14px #17255412; }
    h2 { margin-top: 0; color: #173b70; }
    .grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }
    label { display: block; font-size: 13px; font-weight: bold; margin-bottom: 6px; }
    input { width: 100%; padding: 11px; border: 1px solid #cbd5e1; border-radius: 7px; font-size: 14px; }
    button, .btn { border: 0; border-radius: 7px; padding: 10px 15px; background: #2563eb; color: white; cursor: pointer; text-decoration: none; font-size: 14px; display: inline-block; }
    button:hover, .btn:hover { background: #1d4ed8; }
    .secondary { background: #64748b; } .danger { background: #dc2626; } .edit { background: #0f766e; }
    .actions { display: flex; gap: 7px; align-items: center; }
    .actions form { margin: 0; }
    .search { display: flex; gap: 8px; margin-bottom: 14px; }
    .search input { max-width: 340px; }
    table { width: 100%; border-collapse: collapse; }
    th, td { padding: 12px 10px; text-align: left; border-bottom: 1px solid #e5e7eb; }
    th { background: #eff6ff; color: #173b70; }
    .message { background: #dcfce7; color: #166534; padding: 11px 14px; border-radius: 7px; margin-bottom: 15px; }
    .empty { text-align: center; color: #64748b; padding: 25px; }
    @media (max-width: 700px) { .grid { grid-template-columns: 1fr; } .table-wrap { overflow-x: auto; } }
  </style>
</head>
<body>
<header>
  <h1>Student Management System</h1>
  <p>Manage student records in one simple application</p>
</header>
<main>
  {% with messages = get_flashed_messages() %}
    {% for message in messages %}<div class="message">{{ message }}</div>{% endfor %}
  {% endwith %}

  <section class="card">
    <h2>{{ "Edit Student" if student else "Add New Student" }}</h2>
    <form method="post" action="{{ url_for('update_student', student_id=student.id) if student else url_for('add_student') }}">
      <div class="grid">
        <div><label for="name">Student Name</label><input id="name" name="name" value="{{ student.name if student else '' }}" placeholder="Enter full name" required></div>
        <div><label for="roll_no">Roll Number</label><input id="roll_no" name="roll_no" value="{{ student.roll_no if student else '' }}" placeholder="e.g. IT2026001" required></div>
        <div><label for="department">Department</label><input id="department" name="department" value="{{ student.department if student else '' }}" placeholder="e.g. Information Technology" required></div>
        <div><label for="year">Year</label><input id="year" name="year" type="number" min="1" max="6" value="{{ student.year if student else '' }}" placeholder="e.g. 3" required></div>
        <div><label for="email">Email</label><input id="email" name="email" type="email" value="{{ student.email if student else '' }}" placeholder="student@example.com" required></div>
      </div>
      <p>
        <button type="submit">{{ "Save Changes" if student else "Add Student" }}</button>
        {% if student %}<a class="btn secondary" href="{{ url_for('home') }}">Cancel</a>{% endif %}
      </p>
    </form>
  </section>

  <section class="card">
    <h2>Student Records ({{ students|length }})</h2>
    <form class="search" method="get" action="{{ url_for('home') }}">
      <input name="q" value="{{ q }}" placeholder="Search name, roll number or department">
      <button type="submit">Search</button>
      {% if q %}<a class="btn secondary" href="{{ url_for('home') }}">Clear</a>{% endif %}
    </form>
    <div class="table-wrap">
    <table>
      <thead><tr><th>Roll No.</th><th>Name</th><th>Department</th><th>Year</th><th>Email</th><th>Actions</th></tr></thead>
      <tbody>
      {% for s in students %}
        <tr>
          <td>{{ s.roll_no }}</td><td>{{ s.name }}</td><td>{{ s.department }}</td><td>{{ s.year }}</td><td>{{ s.email }}</td>
          <td><div class="actions">
            <a class="btn edit" href="{{ url_for('edit_student', student_id=s.id) }}">Edit</a>
            <form method="post" action="{{ url_for('delete_student', student_id=s.id) }}" onsubmit="return confirm('Delete this student record?')">
              <button class="danger" type="submit">Delete</button>
            </form>
          </div></td>
        </tr>
      {% else %}
        <tr><td class="empty" colspan="6">No student records found. Add a student using the form above.</td></tr>
      {% endfor %}
      </tbody>
    </table>
    </div>
  </section>
</main>
</body>
</html>
"""

def get_db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection

def initialize_db():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                roll_no TEXT NOT NULL UNIQUE,
                department TEXT NOT NULL,
                year INTEGER NOT NULL,
                email TEXT NOT NULL
            )
        """)

@app.route("/")
def home():
    q = request.args.get("q", "").strip()
    with get_db() as db:
        if q:
            pattern = f"%{q}%"
            rows = db.execute("""
                SELECT * FROM students
                WHERE name LIKE ? OR roll_no LIKE ? OR department LIKE ?
                ORDER BY id DESC
            """, (pattern, pattern, pattern)).fetchall()
        else:
            rows = db.execute("SELECT * FROM students ORDER BY id DESC").fetchall()
    return render_template_string(PAGE, students=rows, student=None, q=q)

@app.route("/add", methods=["POST"])
def add_student():
    values = (
        request.form.get("name", "").strip(),
        request.form.get("roll_no", "").strip(),
        request.form.get("department", "").strip(),
        request.form.get("year", "").strip(),
        request.form.get("email", "").strip()
    )
    if not all(values):
        flash("Please fill in all fields.")
        return redirect(url_for("home"))
    try:
        with get_db() as db:
            db.execute(
                "INSERT INTO students (name, roll_no, department, year, email) VALUES (?, ?, ?, ?, ?)",
                (values[0], values[1], values[2], int(values[3]), values[4])
            )
        flash("Student added successfully.")
    except sqlite3.IntegrityError:
        flash("That roll number already exists. Please use a unique roll number.")
    except ValueError:
        flash("Year must be a valid number.")
    return redirect(url_for("home"))

@app.route("/edit/<int:student_id>")
def edit_student(student_id):
    with get_db() as db:
        student = db.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
        rows = db.execute("SELECT * FROM students ORDER BY id DESC").fetchall()
    if student is None:
        flash("Student record not found.")
        return redirect(url_for("home"))
    return render_template_string(PAGE, students=rows, student=student, q="")

@app.route("/update/<int:student_id>", methods=["POST"])
def update_student(student_id):
    values = (
        request.form.get("name", "").strip(),
        request.form.get("roll_no", "").strip(),
        request.form.get("department", "").strip(),
        request.form.get("year", "").strip(),
        request.form.get("email", "").strip()
    )
    if not all(values):
        flash("Please fill in all fields.")
        return redirect(url_for("edit_student", student_id=student_id))
    try:
        with get_db() as db:
            db.execute("""
                UPDATE students SET name=?, roll_no=?, department=?, year=?, email=?
                WHERE id=?
            """, (values[0], values[1], values[2], int(values[3]), values[4], student_id))
        flash("Student details updated successfully.")
    except sqlite3.IntegrityError:
        flash("That roll number is already used by another student.")
    except ValueError:
        flash("Year must be a valid number.")
    return redirect(url_for("home"))

@app.route("/delete/<int:student_id>", methods=["POST"])
def delete_student(student_id):
    with get_db() as db:
        db.execute("DELETE FROM students WHERE id = ?", (student_id,))
    flash("Student record deleted.")
    return redirect(url_for("home"))

if __name__ == "__main__":
    initialize_db()
    app.run(host="0.0.0.0", port=5000, debug=False)
