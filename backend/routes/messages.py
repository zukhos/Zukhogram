from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from ..auth import find_user_by_nickname, require_user, user_to_dict
from ..database import get_db
from ..models import Attachment, Message, User, new_public_id
from ..storage import attachment_path, build_mail_export, save_uploads, safe_name


router = APIRouter(prefix="/api", tags=["messages"])


def attachment_to_dict(attachment: Attachment) -> dict:
    return {
        "id": attachment.id,
        "name": attachment.original_name,
        "relativePath": attachment.relative_path,
        "sizeBytes": attachment.size_bytes,
        "contentType": attachment.content_type,
    }


def message_to_dict(message: Message, viewer: User) -> dict:
    other = message.recipient if message.sender_id == viewer.id else message.sender
    return {
        "id": message.public_id,
        "text": message.text,
        "createdAt": message.created_at.isoformat(),
        "sender": user_to_dict(message.sender),
        "recipient": user_to_dict(message.recipient),
        "otherUser": user_to_dict(other),
        "isMine": message.sender_id == viewer.id,
        "attachments": [attachment_to_dict(attachment) for attachment in message.attachments],
    }


def get_message_for_user(db: Session, public_id: str, user: User) -> Message:
    message = (
        db.query(Message)
        .options(joinedload(Message.attachments), joinedload(Message.sender), joinedload(Message.recipient))
        .filter(Message.public_id == public_id)
        .first()
    )
    if not message:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Сообщение не найдено.")
    if user.id not in {message.sender_id, message.recipient_id}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Нет доступа к сообщению.")
    return message


@router.get("/messages")
def list_messages(user: User = Depends(require_user), db: Session = Depends(get_db)) -> list[dict]:
    messages = (
        db.query(Message)
        .options(joinedload(Message.attachments), joinedload(Message.sender), joinedload(Message.recipient))
        .filter(or_(Message.sender_id == user.id, Message.recipient_id == user.id))
        .order_by(Message.created_at.asc())
        .limit(500)
        .all()
    )
    return [message_to_dict(message, user) for message in messages]


@router.post("/messages")
async def send_message(
    recipient_nickname: str = Form(),
    text: str = Form(""),
    files: list[UploadFile] = File(default=[]),
    relative_paths: list[str] = Form(default=[]),
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
) -> dict:
    recipient = find_user_by_nickname(db, recipient_nickname)
    if not recipient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Получатель не найден.")
    if recipient.id == user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Нельзя отправить сообщение самому себе.")
    if not text.strip() and not files:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Добавьте текст или файл.")

    message = Message(
        public_id=new_public_id(),
        sender_id=user.id,
        recipient_id=recipient.id,
        text=text.strip(),
    )
    db.add(message)
    db.flush()

    saved_uploads = await save_uploads(message.public_id, files, relative_paths)
    for saved in saved_uploads:
        db.add(
            Attachment(
                message_id=message.id,
                original_name=saved.original_name,
                relative_path=saved.relative_path,
                stored_path=saved.stored_path,
                content_type=saved.content_type,
                size_bytes=saved.size_bytes,
            )
        )

    db.commit()
    db.refresh(message)
    return message_to_dict(get_message_for_user(db, message.public_id, user), user)


@router.get("/messages/{public_id}/attachments/{attachment_id}/download")
def download_attachment(
    public_id: str,
    attachment_id: int,
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
) -> FileResponse:
    message = get_message_for_user(db, public_id, user)
    attachment = next((item for item in message.attachments if item.id == attachment_id), None)
    if not attachment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Вложение не найдено.")

    path = attachment_path(attachment)
    if not path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Файл отсутствует на сервере.")

    return FileResponse(path, filename=safe_name(attachment.original_name), media_type=attachment.content_type)


@router.get("/mail/export")
def export_mail(user: User = Depends(require_user), db: Session = Depends(get_db)) -> FileResponse:
    messages = (
        db.query(Message)
        .options(joinedload(Message.attachments), joinedload(Message.sender), joinedload(Message.recipient))
        .filter(or_(Message.sender_id == user.id, Message.recipient_id == user.id))
        .order_by(Message.created_at.asc())
        .all()
    )
    export_path = build_mail_export(user, messages)
    return FileResponse(export_path, filename="zukhogram_mail.zip", media_type="application/zip")
