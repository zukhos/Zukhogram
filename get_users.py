from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from backend.database import engine


def main() -> int:
    try:
        with engine.connect() as connection:
            users = connection.execute(
                text("select id, nickname, password, created_at from users order by id")
            ).fetchall()
    except SQLAlchemyError as exc:
        print("Не удалось прочитать пользователей из базы.")
        print(exc)
        return 1

    if not users:
        print("Пользователей пока нет.")
        return 0

    print("ID | Ник | Пароль | Дата регистрации")
    print("-" * 70)
    for user in users:
        print(f"{user.id} | {user.nickname} | {user.password} | {user.created_at}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
