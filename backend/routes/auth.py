from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from ..auth import find_user_by_nickname, login_user, logout_user, normalize_nickname, require_user, user_to_dict
from ..database import get_db
from ..models import User
from ..schemas import Credentials


router = APIRouter(prefix="/api", tags=["auth"])


@router.post("/register")
def register(credentials: Credentials, response: Response, db: Session = Depends(get_db)) -> dict:
    nickname = credentials.nickname.strip()
    nickname_key = normalize_nickname(nickname)
    if not nickname_key:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Ник не может быть пустым.")
    if find_user_by_nickname(db, nickname):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Такой ник уже занят.")

    user = User(nickname=nickname, nickname_key=nickname_key, password=credentials.password)
    db.add(user)
    db.commit()
    db.refresh(user)
    login_user(response, user)
    return user_to_dict(user)


@router.post("/login")
def login(credentials: Credentials, response: Response, db: Session = Depends(get_db)) -> dict:
    user = find_user_by_nickname(db, credentials.nickname)
    if not user or user.password != credentials.password:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Неверный ник или пароль.")

    login_user(response, user)
    return user_to_dict(user)


@router.post("/logout")
def logout(response: Response) -> dict:
    logout_user(response)
    return {"ok": True}


@router.get("/me")
def me(user: User = Depends(require_user)) -> dict:
    return user_to_dict(user)
