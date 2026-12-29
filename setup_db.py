"""Run once: creates the database, tables, sample projects and the admin account."""
import os
from pathlib import Path

from werkzeug.security import generate_password_hash

from db import connect, query

name = os.getenv("DB_NAME", "student_projects")
if not name.replace("_", "").isalnum():
    raise SystemExit("DB_NAME may contain only letters, numbers and _")
conn = connect(use_db=False)
with conn.cursor() as cur:
    cur.execute(f"CREATE DATABASE IF NOT EXISTS `{name}` CHARACTER SET utf8mb4")
    cur.execute(f"USE `{name}`")
    for statement in Path(__file__).with_name("schema.sql").read_text(encoding="utf-8").split(";\n"):
        if statement.strip():
            cur.execute(statement)
    cur.execute("SELECT COUNT(*) AS n FROM projects")
    if cur.fetchone()["n"] == 0:
        cur.execute(Path(__file__).with_name("sample_data.sql").read_text(encoding="utf-8"))
conn.close()

email, password = os.getenv("ADMIN_EMAIL", "").lower(), os.getenv("ADMIN_PASSWORD", "")
if not email or len(password) < 8:
    raise SystemExit("Set ADMIN_EMAIL and ADMIN_PASSWORD (8+ characters) in .env")
if not query("SELECT id FROM users WHERE email=%s", (email,), one=True):
    query("INSERT INTO users (name,email,password_hash,role) VALUES (%s,%s,%s,'admin')",
          ("Admin", email, generate_password_hash(password)))
print("Database ready.")
