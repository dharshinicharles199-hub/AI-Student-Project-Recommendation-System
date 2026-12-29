"""MySQL connection helper."""
import os
import pymysql
from dotenv import load_dotenv

load_dotenv()


def connect(use_db=True):
    ssl_args = {}

    ca_cert = os.getenv("DB_SSL_CA")

    if ca_cert:
        ca_path = "/tmp/tidb-ca.pem"

        with open(ca_path, "w") as cert_file:
            cert_file.write(ca_cert.replace("\\n", "\n"))

        ssl_args["ssl"] = {"ca": ca_path}

    return pymysql.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "student_projects") if use_db else None,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
        **ssl_args
    )


def query(sql, args=(), one=False):
    """Run one SQL statement."""
    conn = connect()

    try:
        with conn.cursor() as cur:
            cur.execute(sql, args)

            if sql.lstrip().upper().startswith("SELECT"):
                rows = list(cur.fetchall())
                return (rows[0] if rows else None) if one else rows

            return cur.lastrowid

    finally:
        conn.close()
