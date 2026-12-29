"""python -m app.dump_schema > database/schema.sql : write the tables as plain MySQL."""
from sqlalchemy.dialects import mysql
from sqlalchemy.schema import CreateIndex, CreateTable
from .extensions import db
from . import models  # noqa: F401  (registers the tables)

print("""-- NutriVision database, MySQL 8.0 or later.
-- Run as an administrator:   mysql -u root -p < database/schema.sql
-- Then load the nutrition data:   flask --app run init-db

CREATE DATABASE IF NOT EXISTS nutrivision CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE nutrivision;""")
for t in db.metadata.sorted_tables:
    ddl = str(CreateTable(t, if_not_exists=True).compile(dialect=mysql.dialect())).strip().replace("\t", "    ")
    extra = "".join(f",\n    {'UNIQUE ' if i.unique else ''}INDEX {i.name} ({', '.join(c.name for c in i.columns)})" for i in sorted(t.indexes, key=lambda i: i.name))
    print("\n" + ddl.rstrip(")\n ").rstrip() + (")" if ddl.rstrip(")\n ").count("(") - ddl.rstrip(")\n ").count(")") > 1 else "") + extra + "\n) ENGINE=InnoDB;")
