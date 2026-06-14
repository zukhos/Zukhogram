import os

import psycopg
from psycopg import sql
from sqlalchemy.exc import OperationalError as SqlAlchemyOperationalError
from sqlalchemy.engine import make_url

from backend.config import settings
from backend.database import create_tables


def create_database_if_needed() -> None:
    url = make_url(settings.database_url)
    db_name = url.database or "zukhogram"
    admin_db = os.getenv("ZUKHOGRAM_ADMIN_DB", "postgres")

    print(f"Connecting to PostgreSQL: {url.host}:{url.port or 5432}/{admin_db}")
    with psycopg.connect(
        host=url.host or "127.0.0.1",
        port=url.port or 5432,
        user=url.username or "postgres",
        password=url.password or "",
        dbname=admin_db,
        autocommit=True,
    ) as connection:
        exists = connection.execute("select 1 from pg_database where datname = %s", (db_name,)).fetchone()
        if exists:
            print(f"Database already exists: {db_name}")
            return

        connection.execute(sql.SQL("create database {}").format(sql.Identifier(db_name)))
        print(f"Database created: {db_name}")


def main() -> None:
    try:
        create_database_if_needed()
        create_tables()
    except (psycopg.OperationalError, SqlAlchemyOperationalError) as exc:
        print()
        print("Cannot connect to PostgreSQL.")
        print(f"Current database URL: {settings.database_url}")
        print("Edit database URL in .env, for example:")
        print("ZUKHOGRAM_DATABASE_URL=postgresql+psycopg://USER:PASSWORD@127.0.0.1:5432/zukhogram")
        raise SystemExit(1) from exc

    print("Tables are ready.")


if __name__ == "__main__":
    main()
