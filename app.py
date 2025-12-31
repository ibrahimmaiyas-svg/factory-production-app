from flask import Flask, render_template, request, redirect, session, send_file
import csv, os, io
from datetime import date, datetime
import pandas as pd

app = Flask(__name__)
app.secret_key = "factory-secret-key"

FILE = "production_data.csv"
FIELDS = ["date", "unit", "ws", "qty", "timestamp"]

USERS = {
    "admin": "admin123",
    "A": "unitA123",
    "B": "unitB123"
}

if not os.path.exists(FILE):
    with open(FILE, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(FIELDS)

def read_all():
    rows = []
    with open(FILE, newline="") as f:
        reader = csv.DictReader(f)
        for r in reader:
            r["qty"] = int(r["qty"])
            rows.append(r)
    return rows

def write_all(rows):
    with open(FILE, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for r in rows:
            writer.writerow(r)

@app.before_request
def defaults():
    if "active_date" not in session:
        session["active_date"] = date.today().isoformat()

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        role = request.form.get("role")
        password = request.form.get("password")
        if USERS.get(role) == password:
            session["role"] = role
            return redirect("/")
        return render_template("login.html", error="Invalid login")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

def require_login():
    return "role" in session

@app.route("/", methods=["GET", "POST"])
def index():
    if not require_login():
        return redirect("/login")

    role = session["role"]
    if request.args.get("date"):
        session["active_date"] = request.args.get("date")
    active_date = session["active_date"]

    if request.method == "POST":
        ws = request.form.get("ws","").strip().lower()
        qty = request.form.get("qty")
        unit = request.form.get("unit")

        if role in ["A","B"]:
            unit = role  # force unit for supervisors

        if ws and qty and int(qty)>0:
            with open(FILE, "a", newline="") as f:
                writer = csv.writer(f)
                writer.writerow([active_date, unit, ws, int(qty),
                                 datetime.now().strftime("%Y-%m-%d %H:%M:%S")])
        return redirect("/")

    data = read_all()

    ws_dates = {}
    for d in data:
        ws_dates.setdefault(d["ws"], set()).add(d["date"])

    day_data = [d for d in data if d["date"] == active_date]
    for d in day_data:
        d["duplicate"] = len(ws_dates[d["ws"]]) > 1
        d["used_dates"] = ", ".join(sorted(ws_dates[d["ws"]]))

    unit_a = [d for d in day_data if d["unit"]=="A"]
    unit_b = [d for d in day_data if d["unit"]=="B"]

    return render_template(
        "index.html",
        active_date=active_date,
        unit_a=unit_a,
        unit_b=unit_b,
        role=role,
        total_a=sum(d["qty"] for d in unit_a),
        total_b=sum(d["qty"] for d in unit_b),
        grand_total=sum(d["qty"] for d in day_data)
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
