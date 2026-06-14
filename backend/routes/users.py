from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..auth import require_user, user_to_dict
from ..database import get_db
from ..models import User


router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("")
def list_users(
    query: str = "",
    current_user: User = Depends(require_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    users_query = db.query(User).filter(User.id != current_user.id)

    if query.strip():
        users_query = users_query.filter(func.lower(User.nickname).contains(query.strip().lower()))

    users = users_query.order_by(User.nickname.asc()).limit(100).all()
    return [user_to_dict(user) for user in users]
