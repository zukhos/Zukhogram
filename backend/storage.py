import re
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from fastapi import HTTPException, UploadFile, status

from .config import settings
from .models import Attachment, Message, User


SAFE_NAME_RE = re.compile(r"[^a-zA-Zа-яА-Я0-9._ -]+")
CHUNK_SIZE = 1024 * 1024


@dataclass(frozen=True)
class SavedUpload:
    original_name: str
    relative_path: str
    stored_path: str
    content_type: str
    size_bytes: int


def ensure_storage() -> None:
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    settings.export_dir.mkdir(parents=True, exist_ok=True)


def safe_name(value: str, fallback: str = "file") -> str:
    cleaned = SAFE_NAME_RE.sub("_", value.strip()).strip(" ._")
    return cleaned or fallback


def safe_relative_path(value: str, fallback: str) -> str:
    parts = []
    for part in value.replace("\\", "/").split("/"):
        if not part or part in {".", ".."}:
            continue
        parts.append(safe_name(part, "item"))
    return "/".join(parts) if parts else safe_name(fallback)


def attachment_path(attachment: Attachment) -> Path:
    return settings.upload_dir / Path(attachment.stored_path)


def unique_path(root: Path, relative_path: str) -> tuple[Path, str]:
    target = root / Path(relative_path)
    if not target.exists():
        return target, relative_path

    stem = target.stem
    suffix = target.suffix
    parent = target.parent
    for index in range(2, 10_000):
        candidate = parent / f"{stem}_{index}{suffix}"
        if not candidate.exists():
            new_relative = str(candidate.relative_to(root)).replace("\\", "/")
            return candidate, new_relative

    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Слишком много файлов с одинаковыми именами.")


async def save_uploads(
    message_public_id: str,
    uploads: list[UploadFile],
    relative_paths: list[str],
) -> list[SavedUpload]:
    ensure_storage()
    message_dir = settings.upload_dir / message_public_id
    message_dir.mkdir(parents=True, exist_ok=True)

    saved = []
    total_bytes = 0

    for index, upload in enumerate(uploads):
        raw_relative_path = relative_paths[index] if index < len(relative_paths) else upload.filename
        clean_relative_path = safe_relative_path(raw_relative_path or upload.filename, upload.filename or "file")
        target, clean_relative_path = unique_path(message_dir, clean_relative_path)
        target.parent.mkdir(parents=True, exist_ok=True)

        size_bytes = 0
        try:
            with target.open("wb") as target_file:
                while True:
                    chunk = await upload.read(CHUNK_SIZE)
                    if not chunk:
                        break

                    size_bytes += len(chunk)
                    total_bytes += len(chunk)
                    if total_bytes > settings.max_upload_bytes:
                        raise HTTPException(
                            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                            detail=f"Файлы больше лимита {settings.max_upload_mb} МБ.",
                        )
                    target_file.write(chunk)
        except HTTPException:
            target.unlink(missing_ok=True)
            raise

        stored_path = str((Path(message_public_id) / clean_relative_path)).replace("\\", "/")
        saved.append(
            SavedUpload(
                original_name=safe_name(upload.filename or Path(clean_relative_path).name),
                relative_path=clean_relative_path,
                stored_path=stored_path,
                content_type=upload.content_type or "application/octet-stream",
                size_bytes=size_bytes,
            )
        )

    return saved


def build_mail_export(user: User, messages: list[Message]) -> Path:
    ensure_storage()
    export_path = settings.export_dir / f"zukhogram_mail_{user.id}.zip"

    with ZipFile(export_path, "w", ZIP_DEFLATED) as archive:
        lines = ["Zukhogram mail export", f"User: {user.nickname}", ""]
        for message in messages:
            direction = "IN" if message.recipient_id == user.id else "OUT"
            other = message.sender if direction == "IN" else message.recipient
            lines.append(f"[{direction}] {message.created_at.isoformat()} {other.nickname}")
            if message.text:
                lines.append(message.text)
            if message.attachments:
                lines.append("Attachments:")
                for attachment in message.attachments:
                    lines.append(f"- {attachment.relative_path} ({attachment.size_bytes} bytes)")
            lines.append("")

        archive.writestr("mail.txt", "\n".join(lines))

        for message in messages:
            direction = "inbox" if message.recipient_id == user.id else "outbox"
            for attachment in message.attachments:
                path = attachment_path(attachment)
                if path.exists():
                    archive_name = f"attachments/{direction}/{message.public_id}/{attachment.relative_path}"
                    archive.write(path, archive_name)

    return export_path
