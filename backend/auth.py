from fastapi import Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from .database import get_db
from .models import User


COOKIE_NAME = "zukhogram_user_id"


def normalize_nickname(nickname: str) -> str:
    return nickname.strip().casefold()


def user_to_dict(user: User) -> dict:
    return {
        "id": user.id,
        "nickname": user.nickname,
        "createdAt": user.created_at.isoformat(),
    }


def find_user_by_nickname(db: Session, nickname: str) -> User | None:
    return db.query(User).filter(User.nickname_key == normalize_nickname(nickname)).first()


def login_user(response: Response, user: User) -> None:
    response.set_cookie(COOKIE_NAME, str(user.id), httponly=True, samesite="lax")


def logout_user(response: Response) -> None:
    response.delete_cookie(COOKIE_NAME)


def require_user(request: Request, db: Session = Depends(get_db)) -> User:
    raw_user_id = request.cookies.get(COOKIE_NAME)
    if not raw_user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Нужно войти.")

    try:
        user_id = int(raw_user_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Сессия повреждена.") from exc

    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Пользователь не найден.")
    return user
