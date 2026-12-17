from datetime import date, timedelta
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from db import query, execute
from ml.predict import predict_risk
import config

app = Flask(__name__)
app.secret_key = config.SECRET_KEY

LATEST_PRED = """
    SELECT p.* FROM predictions p
    JOIN (SELECT equipment_id, MAX(id) mid FROM predictions GROUP BY equipment_id) m ON p.id = m.mid
"""

def login_required(f):
    @wraps(f)
    def wrapper(*a, **kw):
        if "user" not in session:
            return redirect(url_for("login"))
        return f(*a, **kw)
    return wrapper

def ensure_admin():
    u, pw = config.DEFAULT_ADMIN
    if not query("SELECT id FROM users WHERE username=%s", (u,), one=True):
        execute("INSERT INTO users (username, password_hash, role) VALUES (%s,%s,'admin')",
                (u, generate_password_hash(pw)))

# ---------- Auth ----------
@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = query("SELECT * FROM users WHERE username=%s", (request.form["username"],), one=True)
        if user and check_password_hash(user["password_hash"], request.form["password"]):
            session["user"] = user["username"]
            return redirect(url_for("dashboard"))
        flash("Invalid username or password", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ---------- Dashboard ----------
@app.route("/dashboard")
@login_required
def dashboard():
    total = query("SELECT COUNT(*) c FROM equipment", one=True)["c"]
    rows = query(f"SELECT risk_level, COUNT(*) c FROM ({LATEST_PRED}) t GROUP BY risk_level")
    counts = {"Low": 0, "Medium": 0, "High": 0}
    for r in rows:
        counts[r["risk_level"]] = r["c"]
    high = query(f"""SELECT e.id, e.name, e.location, p.failure_probability
                     FROM equipment e JOIN ({LATEST_PRED}) p ON p.equipment_id = e.id
                     WHERE p.risk_level='High' ORDER BY p.failure_probability DESC""")
    upcoming = query("""SELECT m.*, e.name FROM maintenance m JOIN equipment e ON e.id=m.equipment_id
                        WHERE m.status != 'Completed' ORDER BY m.scheduled_date LIMIT 5""")
    return render_template("dashboard.html", total=total, counts=counts, high=high, upcoming=upcoming)

# ---------- Equipment CRUD ----------
@app.route("/equipment")
@login_required
def equipment_list():
    items = query(f"""SELECT e.*, p.risk_level, p.failure_probability FROM equipment e
                      LEFT JOIN ({LATEST_PRED}) p ON p.equipment_id = e.id ORDER BY e.id DESC""")
    return render_template("equipment.html", items=items)

@app.route("/equipment/add", methods=["GET", "POST"])
@login_required
def equipment_add():
    if request.method == "POST":
        f = request.form
        execute("INSERT INTO equipment (name,type,location,install_date,status) VALUES (%s,%s,%s,%s,%s)",
                (f["name"], f["type"], f["location"], f["install_date"] or None, f["status"]))
        flash("Equipment added", "success")
        return redirect(url_for("equipment_list"))
    return render_template("equipment_form.html", item=None)

@app.route("/equipment/<int:eid>/edit", methods=["GET", "POST"])
@login_required
def equipment_edit(eid):
    if request.method == "POST":
        f = request.form
        execute("UPDATE equipment SET name=%s,type=%s,location=%s,install_date=%s,status=%s WHERE id=%s",
                (f["name"], f["type"], f["location"], f["install_date"] or None, f["status"], eid))
        flash("Equipment updated", "success")
        return redirect(url_for("equipment_list"))
    return render_template("equipment_form.html", item=query("SELECT * FROM equipment WHERE id=%s", (eid,), one=True))

@app.route("/equipment/<int:eid>/delete", methods=["POST"])
@login_required
def equipment_delete(eid):
    execute("DELETE FROM equipment WHERE id=%s", (eid,))
    flash("Equipment deleted", "info")
    return redirect(url_for("equipment_list"))

# ---------- Prediction ----------
@app.route("/predict", methods=["GET", "POST"])
@login_required
def predict():
    equipment = query("SELECT id, name FROM equipment WHERE status != 'Retired' ORDER BY name")
    result = None
    if request.method == "POST":
        f = request.form
        eid = int(f["equipment_id"])
        t, v, p, h = (float(f[k]) for k in ("temperature", "vibration", "pressure", "operating_hours"))
        prob, level = predict_risk(t, v, p, h)
        rid = execute("""INSERT INTO sensor_readings (equipment_id,temperature,vibration,pressure,operating_hours)
                         VALUES (%s,%s,%s,%s,%s)""", (eid, t, v, p, h))
        execute("INSERT INTO predictions (equipment_id,reading_id,failure_probability,risk_level) VALUES (%s,%s,%s,%s)",
                (eid, rid, prob, level))
        result = {"prob": round(prob * 100, 1), "level": level, "equipment_id": eid}
        if level == "High" and not query(
                "SELECT id FROM maintenance WHERE equipment_id=%s AND status!='Completed'", (eid,), one=True):
            execute("INSERT INTO maintenance (equipment_id,scheduled_date,remarks) VALUES (%s,%s,%s)",
                    (eid, date.today() + timedelta(days=2), "Auto-scheduled: High failure risk"))
            flash("High risk detected - maintenance auto-scheduled in 2 days.", "warning")
    return render_template("predict.html", equipment=equipment, result=result)

# ---------- Maintenance ----------
@app.route("/maintenance", methods=["GET", "POST"])
@login_required
def maintenance():
    if request.method == "POST":
        f = request.form
        execute("INSERT INTO maintenance (equipment_id,scheduled_date,remarks) VALUES (%s,%s,%s)",
                (f["equipment_id"], f["scheduled_date"], f["remarks"]))
        flash("Maintenance scheduled", "success")
        return redirect(url_for("maintenance"))
    equipment = query("SELECT id, name FROM equipment ORDER BY name")
    items = query("""SELECT m.*, e.name FROM maintenance m JOIN equipment e ON e.id=m.equipment_id
                     ORDER BY m.status='Completed', m.scheduled_date""")
    return render_template("maintenance.html", equipment=equipment, items=items,
                           preselect=request.args.get("equipment_id", type=int))

@app.route("/maintenance/<int:mid>/status", methods=["POST"])
@login_required
def maintenance_status(mid):
    status = request.form["status"]
    if status not in ("Pending", "In Progress", "Completed"):
        return redirect(url_for("maintenance"))
    execute("UPDATE maintenance SET status=%s, completed_on=%s WHERE id=%s",
            (status, date.today() if status == "Completed" else None, mid))
    flash("Status updated", "success")
    return redirect(url_for("maintenance"))

# ---------- History ----------
@app.route("/history")
@login_required
def history():
    eid = request.args.get("equipment_id", type=int)
    q = request.args.get("q", "").strip()
    sql = """SELECT m.*, e.name FROM maintenance m JOIN equipment e ON e.id=m.equipment_id
             WHERE m.status='Completed'"""
    params = []
    if eid:
        sql += " AND m.equipment_id=%s"; params.append(eid)
    if q:
        sql += " AND (e.name LIKE %s OR m.remarks LIKE %s)"; params += [f"%{q}%", f"%{q}%"]
    records = query(sql + " ORDER BY m.completed_on DESC", tuple(params))
    preds = query("""SELECT p.*, e.name FROM predictions p JOIN equipment e ON e.id=p.equipment_id
                     """ + ("WHERE p.equipment_id=%s " if eid else "") + "ORDER BY p.id DESC LIMIT 20",
                  (eid,) if eid else ())
    equipment = query("SELECT id, name FROM equipment ORDER BY name")
    return render_template("history.html", records=records, preds=preds, equipment=equipment, eid=eid, q=q)

if __name__ == "__main__":
    ensure_admin()
    app.run(debug=True)
