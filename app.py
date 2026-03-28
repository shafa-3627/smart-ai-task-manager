from flask import Flask, request, send_file
from datetime import datetime, timedelta
import json

app = Flask(__name__)

tasks = []
current_file = None

# ---------- FILE ----------
def get_file_name():
    return f"tasks_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

def save_tasks():
    global current_file
    if current_file:
        with open(current_file, "w") as f:
            json.dump(tasks, f, indent=2)

# ---------- REMOVE DUPLICATES ----------
def remove_duplicates(task_list):
    seen = set()
    unique = []
    for t in task_list:
        key = t["task"].lower().strip()
        if key not in seen:
            seen.add(key)
            unique.append(t)
    return unique

# ---------- EXTRACT ----------
def extract_tasks(text):
    extracted = []
    lines = text.split("\n")

    for line in lines:
        if not line.strip():
            continue

        task = line.strip()
        owner = "Unassigned"

        if "@" in task:
            parts = task.split("@")
            task = parts[0].strip()
            owner = parts[1].strip()

        if "tomorrow" in task.lower():
            deadline = (datetime.today() + timedelta(days=1)).date()
        elif "next week" in task.lower():
            deadline = (datetime.today() + timedelta(days=7)).date()
        else:
            deadline = (datetime.today() + timedelta(days=3)).date()

        priority = "Medium"
        if "urgent" in task.lower():
            priority = "High"

        extracted.append({
            "task": task,
            "owner": owner,
            "deadline": str(deadline),
            "priority": priority,
            "completed": False
        })

    return extracted

# ---------- ROUTE ----------
@app.route("/", methods=["GET", "POST"])
def home():
    global tasks, current_file

    search = request.args.get("search", "").lower()

    if request.method == "POST":

        if "clear" in request.form:
            tasks = []
            save_tasks()

        elif "complete" in request.form:
            idx = int(request.form["complete"])
            tasks[idx]["completed"] = True
            save_tasks()

        elif "delete" in request.form:
            idx = int(request.form["delete"])
            tasks.pop(idx)
            save_tasks()

        else:
            notes = ""

            if "notes" in request.form:
                notes = request.form["notes"]

            if "file" in request.files:
                file = request.files["file"]
                if file and file.filename != "":
                    notes = file.read().decode("utf-8")

            if notes.strip():
                new_tasks = extract_tasks(notes)
                tasks = remove_duplicates(new_tasks)

                current_file = get_file_name()
                save_tasks()

    filtered = [t for t in tasks if search in t["task"].lower()]

    total = len(tasks)
    completed = sum(t["completed"] for t in tasks)
    pending = total - completed
    progress = int((completed / total) * 100) if total else 0

    today = datetime.today().date()

    # ---------- UI ----------
    html = f"""
    <html>
    <head>
    <title>AI Task Manager</title>

    <style>
    body {{
        font-family: 'Poppins', sans-serif;
        background: radial-gradient(circle at 30% 30%, #1e3a8a, #020617);
        color: #e2e8f0;
        padding: 30px;
    }}

    body::after {{
        content: "";
        position: fixed;
        top: 20%;
        left: 40%;
        width: 300px;
        height: 300px;
        background: radial-gradient(circle, #22d3ee, transparent);
        filter: blur(120px);
        opacity: 0.5;
        z-index: -1;
    }}

    textarea {{
        width: 500px;
        height: 140px;
        border-radius: 12px;
        padding: 12px;
        background: rgba(30,41,59,0.6);
        backdrop-filter: blur(10px);
        color: white;
        border: none;
    }}

    button {{
        padding: 10px 18px;
        margin: 6px;
        border-radius: 10px;
        background: #ef4444;
        color: white;
        border: none;
        cursor: pointer;
    }}

    button:hover {{
        background: #dc2626;
        transform: scale(1.05);
    }}

    input {{
        padding: 8px;
        border-radius: 8px;
        border: none;
    }}

    .card {{
        background: rgba(30,41,59,0.6);
        backdrop-filter: blur(15px);
        padding: 18px;
        margin: 12px 0;
        border-radius: 16px;
        box-shadow: 0 0 20px rgba(0,0,0,0.5);
    }}

    .done {{ color: #22c55e; font-weight: bold; }}
    .overdue {{ color: red; font-weight: bold; }}

    .badge {{
        padding: 4px 10px;
        border-radius: 8px;
        font-size: 12px;
    }}

    .high {{ background: #ef4444; }}
    .medium {{ background: #f59e0b; }}

    .progress-container {{
        width: 400px;
        background: #334155;
        border-radius: 20px;
        overflow: hidden;
    }}

    .progress-bar {{
        height: 18px;
        background: linear-gradient(90deg,#22c55e,#4ade80);
        width: {progress}%;
    }}
    </style>
    </head>

    <body>

    <h1>🧠 AI Task Manager</h1>

    <form method="POST" enctype="multipart/form-data">
        <textarea name="notes" placeholder="Enter meeting notes"></textarea><br>
        <button type="submit">🚀 Extract Tasks</button><br>

        <input type="file" name="file">
        <button type="submit">📄 Upload</button>
    </form>

    <form method="GET">
        <input name="search" placeholder="Search task">
        <button type="submit">🔍 Search</button>
    </form>

    <form method="POST">
        <button name="clear">🧹 Clear All</button>
    </form>

    <h2>📊 Summary</h2>
    <p>Total: {total} | Completed: {completed} | Pending: {pending}</p>

    <div class="progress-container">
        <div class="progress-bar"></div>
    </div>

    <h2>📋 Task Board</h2>
    """

    for i, t in enumerate(filtered):
        due = datetime.fromisoformat(t["deadline"]).date()
        overdue = due < today and not t["completed"]

        html += f"""
        <div class="card">
            <h3>{t['task']}</h3>
            👤 {t['owner']}<br>
            ⏰ {t['deadline']} {"<span class='overdue'>⚠ Overdue</span>" if overdue else ""}<br>
            <span class="badge {t['priority'].lower()}">{t['priority']}</span><br><br>

            Status: {"<span class='done'>✔ Completed</span>" if t['completed'] else "Pending"}

            <form method="POST">
                <button name="complete" value="{i}">✅</button>
                <button name="delete" value="{i}">❌</button>
            </form>
        </div>
        """

    html += "</body></html>"
    return html

# ---------- DOWNLOAD ----------
@app.route("/download")
def download():
    if current_file:
        return send_file(current_file, as_attachment=True)
    return "No file"

# ---------- RUN ----------
if __name__ == "__main__":
    app.run(debug=True)