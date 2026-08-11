from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.dependencies.auth import require_roles
from app.models.auth import User, UserRole
from app.models.service import Service, ServiceImage

router = APIRouter(prefix="/uploads", tags=["Uploads"])
ALLOWED = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}


@router.post("/services/{service_id}")
async def upload_service_image(
    service_id: int,
    file: UploadFile = File(...),
    user: User = Depends(require_roles(UserRole.provider)),
    db: Session = Depends(get_db),
):
    service = db.get(Service, service_id)
    if not service or service.provider_id != user.id:
        raise HTTPException(404, "Service not found")
    if file.content_type not in ALLOWED:
        raise HTTPException(400, "Only JPG, PNG and WEBP images are allowed")
    data = await file.read(settings.MAX_UPLOAD_SIZE + 1)
    if len(data) > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(413, "File exceeds 5 MB")
    Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
    name = f"{uuid4().hex}{ALLOWED[file.content_type]}"
    path = Path(settings.UPLOAD_DIR) / name
    path.write_bytes(data)
    image = ServiceImage(
        service_id=service.id,
        file_name=file.filename or name,
        file_path=str(path),
        content_type=file.content_type,
        file_size=len(data),
    )
    db.add(image)
    db.commit()
    db.refresh(image)
    return {"id": image.id, "file_path": image.file_path}
