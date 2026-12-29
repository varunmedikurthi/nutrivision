"""python -m app.dump_schema : write the tables to database/schema.sql as plain PostgreSQL."""
from pathlib import Path
from sqlalchemy import create_mock_engine
from .models import Base

out = ["-- NutriVision database, PostgreSQL 14 or later.",
       "-- setup_postgres.py creates all of this for you. To do it by hand, connect to an empty database and run this file,",
       "-- then load the nutrition data with:  python -m app.seed"]
engine = create_mock_engine("postgresql+psycopg://", lambda s, *a, **k: out.append(str(s.compile(dialect=engine.dialect)).strip().replace("\t", "    ") + ";"))
Base.metadata.create_all(engine, checkfirst=False)
Path("database/schema.sql").write_text("\n\n".join(out) + "\n", encoding="utf-8")
