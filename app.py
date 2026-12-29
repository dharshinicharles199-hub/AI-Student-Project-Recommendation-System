import json
import os
import re
import secrets
from functools import wraps

import pymysql
from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from db import query
from recommender import LEVELS, recommend

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY") or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_SAMESITE="Lax", MAX_CONTENT_LENGTH=100_000)

DEPARTMENTS = ["AI&DS", "CSE", "IT", "ECE", "EEE", "MECH", "CIVIL"]
DOMAINS = ["Machine Learning", "Web Development", "Data Science", "IoT", "Cyber Security",
           "Mobile Apps", "Computer Vision", "NLP"]
FIELDS = {"title": 150, "domain": 60, "difficulty": 20, "departments": 100,
          "skills": 300, "technologies": 300, "description": 2000}


@app.before_request
def csrf_protect():
    session.setdefault("csrf", secrets.token_hex(16))
    if request.method == "POST" and request.form.get("csrf") != session["csrf"]:
        abort(400)


@app.context_processor
def choices():
    return dict(DEPARTMENTS=DEPARTMENTS, DOMAINS=DOMAINS, LEVELS=LEVELS)


def login_required(role):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if session.get("role") != role:
                flash("Please log in to continue.", "warning")
                return redirect(url_for("login" if role == "student" else "admin_login"))
            return view(*args, **kwargs)
        return wrapped
    return decorator


def current_student():
    user = query("SELECT * FROM users WHERE id=%s", (session["uid"],), one=True)
    if not user:
        session.clear()
        abort(403)
    return user


def get_project(pid):
    return query("SELECT * FROM projects WHERE id=%s", (pid,), one=True) or abort(404)


@app.route("/")
def home():
    return render_template("home.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not (2 <= len(name) <= 80 and len(email) <= 120
                and re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) and 8 <= len(password) <= 128):
            flash("Enter your name, a valid email and a password of 8+ characters.", "danger")
        elif query("SELECT id FROM users WHERE email=%s", (email,), one=True):
            flash("That email is already registered. Log in instead.", "danger")
        else:
            query("INSERT INTO users (name,email,password_hash) VALUES (%s,%s,%s)",
                  (name, email, generate_password_hash(password)))
            flash("Account created. Please log in.", "success")
            return redirect(url_for("login"))
    return render_template("auth.html", mode="register")


def do_login(role):
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = query("SELECT * FROM users WHERE email=%s AND role=%s", (email, role), one=True)
        if user and check_password_hash(user["password_hash"], request.form.get("password", "")):
            session.clear()
            session.update(uid=user["id"], role=role, name=user["name"])
            return redirect(url_for("admin" if role == "admin" else "profile"))
        flash("Wrong email or password.", "danger")
    return render_template("auth.html", mode=role)


@app.route("/login", methods=["GET", "POST"])
def login():
    return do_login("student")


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    return do_login("admin")


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


@app.route("/profile", methods=["GET", "POST"])
@login_required("student")
def profile():
    user = current_student()
    if request.method == "POST":
        f = {k: request.form.get(k, "").strip() for k in
             ("name", "department", "year", "skills", "domain", "interests", "experience", "difficulty")}
        valid = (2 <= len(f["name"]) <= 80 and f["department"] in DEPARTMENTS and f["year"] in "1 2 3 4".split()
                 and 0 < len(f["skills"]) <= 300 and f["domain"] in DOMAINS and len(f["interests"]) <= 300
                 and f["experience"] in LEVELS and f["difficulty"] in LEVELS)
        if valid:
            query("UPDATE users SET name=%s,department=%s,year=%s,skills=%s,domain=%s,interests=%s,"
                  "experience=%s,difficulty=%s WHERE id=%s", (*f.values(), user["id"]))
            session["name"] = f["name"]
            flash("Profile saved.", "success")
            return redirect(url_for("profile"))
        flash("Fill every required field (skills up to 300 characters).", "danger")
        user.update(f)
    return render_template("profile.html", u=user)


@app.post("/recommend")
@login_required("student")
def run_recommendation():
    user = current_student()
    if not (user["skills"] and user["department"]):
        flash("Save your profile first.", "warning")
        return redirect(url_for("profile"))
    results = recommend(user, query("SELECT * FROM projects"))
    saved = [{"id": r["id"], "title": r["title"], "score": r["score"]} for r in results]
    query("INSERT INTO history (user_id,skills,results) VALUES (%s,%s,%s)",
          (user["id"], user["skills"], json.dumps(saved)))
    return render_template("projects.html", heading="Recommended for you", projects=results, search=False)


@app.route("/history")
@login_required("student")
def history():
    rows = query("SELECT * FROM history WHERE user_id=%s ORDER BY id DESC LIMIT 20", (session["uid"],))
    for row in rows:
        row["items"] = json.loads(row["results"])
    return render_template("history.html", rows=rows)


@app.route("/projects")
def projects():
    q = request.args.get("q", "").strip()[:100]
    domain, level = request.args.get("domain", ""), request.args.get("difficulty", "")
    sql, args = "SELECT * FROM projects WHERE 1=1", []
    if q:
        sql += " AND (title LIKE %s OR skills LIKE %s OR technologies LIKE %s OR description LIKE %s)"
        args += [f"%{q}%"] * 4
    if domain in DOMAINS:
        sql += " AND domain=%s"
        args.append(domain)
    if level in LEVELS:
        sql += " AND difficulty=%s"
        args.append(level)
    return render_template("projects.html", heading="All projects", search=True,
                           projects=query(sql + " ORDER BY title", args))


@app.route("/projects/<int:pid>")
def detail(pid):
    project = get_project(pid)
    saved = session.get("role") == "student" and query(
        "SELECT user_id FROM favourites WHERE user_id=%s AND project_id=%s", (session["uid"], pid), one=True)
    return render_template("detail.html", p=project, saved=saved)


@app.post("/favourite/<int:pid>")
@login_required("student")
def favourite(pid):
    current_student()
    get_project(pid)
    key = (session["uid"], pid)
    if query("SELECT user_id FROM favourites WHERE user_id=%s AND project_id=%s", key, one=True):
        query("DELETE FROM favourites WHERE user_id=%s AND project_id=%s", key)
        flash("Removed from favourites.", "info")
    else:
        query("INSERT INTO favourites (user_id,project_id) VALUES (%s,%s)", key)
        flash("Saved to favourites.", "success")
    return redirect(url_for("detail", pid=pid))


@app.route("/favourites")
@login_required("student")
def favourites():
    rows = query("SELECT p.* FROM projects p JOIN favourites f ON f.project_id=p.id WHERE f.user_id=%s",
                 (session["uid"],))
    return render_template("projects.html", heading="Your favourites", projects=rows, search=False)


@app.route("/admin")
@login_required("admin")
def admin():
    stats = {label: query(f"SELECT COUNT(*) AS n FROM {table}", one=True)["n"] for label, table in
             (("Projects", "projects"), ("Accounts", "users"), ("Saved", "favourites"), ("Searches", "history"))}
    return render_template("admin.html", stats=stats, projects=query("SELECT * FROM projects ORDER BY id DESC"))


@app.route("/admin/project/new", methods=["GET", "POST"])
@app.route("/admin/project/<int:pid>", methods=["GET", "POST"])
@login_required("admin")
def project_form(pid=None):
    project = get_project(pid) if pid else {}
    if request.method == "POST":
        project = {k: request.form.get(k, "").strip() for k in FIELDS}
        if (all(0 < len(project[k]) <= n for k, n in FIELDS.items())
                and project["domain"] in DOMAINS and project["difficulty"] in LEVELS):
            if pid:
                query("UPDATE projects SET " + ",".join(f"{k}=%s" for k in FIELDS) + " WHERE id=%s",
                      (*project.values(), pid))
            else:
                query(f"INSERT INTO projects ({','.join(FIELDS)}) VALUES ({','.join(['%s'] * len(FIELDS))})",
                      tuple(project.values()))
            flash("Project saved.", "success")
            return redirect(url_for("admin"))
        flash("Fill every field within its length limit.", "danger")
    return render_template("project_form.html", p=project, fields=FIELDS)


@app.post("/admin/project/<int:pid>/delete")
@login_required("admin")
def delete_project(pid):
    query("DELETE FROM projects WHERE id=%s", (pid,))
    flash("Project deleted.", "info")
    return redirect(url_for("admin"))


@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(500)
@app.errorhandler(pymysql.MySQLError)
def handle_error(error):
    code = getattr(error, "code", 500)
    if not isinstance(code, int) or code not in (400, 403, 404):
        app.logger.error("Error: %s", error)
        code = 500
    message = {400: "The form expired. Go back, refresh and try again.", 403: "Please log in again.",
               404: "That page does not exist."}.get(code, "Server error. Check that MySQL is running and .env is correct.")
    return render_template("error.html", code=code, message=message), code


if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG") == "1")
