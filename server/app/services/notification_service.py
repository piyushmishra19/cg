import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.models import Notification, NotificationType
from app.schemas.notification import NotificationCreate, NotificationRead


class NotificationService:
    def __init__(self, db: Session):
        self.db = db

    def list_for_user(self, user_id: uuid.UUID, skip: int = 0, limit: int = 50) -> tuple[list[NotificationRead], int]:
        query = self.db.query(Notification).filter(Notification.user_id == user_id)
        total = query.count()
        items = query.order_by(Notification.created_at.desc()).offset(skip).limit(limit).all()
        return [NotificationRead.model_validate(n) for n in items], total

    def create(self, payload: NotificationCreate) -> NotificationRead:
        notification = Notification(
            user_id=payload.user_id,
            type=NotificationType(payload.type),
            title=payload.title,
            message=payload.message,
            link=payload.link,
        )
        self.db.add(notification)
        self.db.commit()
        self.db.refresh(notification)
        return NotificationRead.model_validate(notification)

    def mark_read(self, notification_id: uuid.UUID, user_id: uuid.UUID) -> Optional[NotificationRead]:
        notification = (
            self.db.query(Notification)
            .filter(Notification.id == notification_id, Notification.user_id == user_id)
            .first()
        )
        if not notification:
            return None
        notification.is_read = True
        notification.read_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(notification)
        return NotificationRead.model_validate(notification)
