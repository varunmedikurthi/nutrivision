"""One-time PostgreSQL setup:  python setup_postgres.py

Asks for the password of the "postgres" user, creates the database and a limited user for the website,
writes the connection settings to .env, creates the tables and loads the nutrition data. Safe to run again.
"""
import getpass
import re
import secrets
import subprocess
import sys
from pathlib import Path

import psycopg
from psycopg import sql

ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".env"
NAME, APP_USER = "nutrivision", "nutrivision_app"


def connect(port):
    for _ in range(3):
        password = getpass.getpass("PostgreSQL password for the user postgres (nothing shows while you type): ")
        try:
            return psycopg.connect(host="127.0.0.1", port=port, user="postgres", password=password, dbname="postgres", autocommit=True, connect_timeout=8)
        except psycopg.OperationalError as e:
            if "password" in str(e).lower():
                print("That password is not correct. Try again.\n")
            else:
                sys.exit(f"Could not connect to PostgreSQL on port {port}. Is it installed and running?\n"
                         "On Windows: open Services, find postgresql, and click Start.\n"
                         f"If you chose another port when installing, run: python setup_postgres.py PORT\n\nDetails: {e}")
    sys.exit("Stopped after 3 wrong passwords. Nothing was changed.")


def write_env(port, password):
    old = ENV.read_text(encoding="utf-8").splitlines() if ENV.exists() else []
    keep = [line for line in old if line.strip() and not re.match(r"\s*(DATABASE_URL|DB_\w+)\s*=", line)]
    if not any(re.match(r"\s*SECRET_KEY\s*=\s*\S", line) for line in keep):
        keep = [line for line in keep if not re.match(r"\s*SECRET_KEY\s*=", line)] + [f"SECRET_KEY={secrets.token_hex(32)}"]
    keep += ["DB_HOST=127.0.0.1", f"DB_PORT={port}", f"DB_NAME={NAME}", f"DB_USER={APP_USER}", f"DB_PASSWORD={password}"]
    ENV.write_text("\n".join(keep) + "\n", encoding="utf-8")


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5432
    password = secrets.token_hex(20)
    user, db = sql.Identifier(APP_USER), sql.Identifier(NAME)
    with connect(port) as c:
        exists = c.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (APP_USER,)).fetchone()
        c.execute(sql.SQL("ALTER ROLE {} LOGIN PASSWORD {}" if exists else "CREATE ROLE {} LOGIN PASSWORD {}").format(user, sql.Literal(password)))
        if not c.execute("SELECT 1 FROM pg_database WHERE datname = %s", (NAME,)).fetchone():
            c.execute(sql.SQL("GRANT {} TO CURRENT_USER").format(user))
            c.execute(sql.SQL("CREATE DATABASE {} OWNER {} ENCODING 'UTF8' TEMPLATE template0").format(db, user))
    print("Database and website user are ready.")
    write_env(port, password)
    print("Connection settings saved in .env.")
    if subprocess.run([sys.executable, "-m", "app.seed"], cwd=ROOT).returncode:
        sys.exit("The tables were not created. Send the message above for help.")
    print("\nDone. The website now uses PostgreSQL. Start it with:  python run.py")


if __name__ == "__main__":
    main()
