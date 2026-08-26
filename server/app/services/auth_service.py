import uuid
from typing import Optional

from sqlalchemy.orm import Session, joinedload

from app.core.roles import parse_role
from app.core.security import create_access_token, hash_password, verify_password
from app.models import (
    Insurer,
    InsurerStaff,
    Laboratory,
    LaboratoryStaff,
    Patient,
    Provider,
    Role,
    RoleName,
    User,
)
from app.schemas.auth import RegisterRequest, RoleRead, TokenResponse, UserRead


class AuthService:
    def __init__(self, db: Session):
        self.db = db

    def _serialize_user(self, user: User) -> UserRead:
        return UserRead(
            id=user.id,
            email=user.email,
            first_name=user.first_name,
            last_name=user.last_name,
            phone=user.phone,
            is_active=user.is_active,
            role=RoleRead(id=user.role.id, name=user.role.name.value, description=user.role.description),
        )

    def login(self, email: str, password: str) -> TokenResponse:
        user = (
            self.db.query(User)
            .options(joinedload(User.role))
            .filter(User.email == email.lower())
            .first()
        )
        if not user or not verify_password(password, user.password_hash):
            raise ValueError("Invalid email or password")
        if not user.is_active:
            raise ValueError("Account is inactive")

        token = create_access_token(
            str(user.id),
            {"email": user.email, "role": user.role.name.value},
        )
        return TokenResponse(token=token, user=self._serialize_user(user))

    def register(self, payload: RegisterRequest) -> TokenResponse:
        existing = self.db.query(User).filter(User.email == payload.email.lower()).first()
        if existing:
            raise ValueError("Email already registered")

        try:
            role_enum = parse_role(payload.role)
        except ValueError as exc:
            raise ValueError(str(exc)) from exc

        role = self.db.query(Role).filter(Role.name == role_enum).first()
        if not role:
            raise ValueError(f"Role not configured: {payload.role}")

        user = User(
            email=payload.email.lower(),
            password_hash=hash_password(payload.password),
            first_name=payload.first_name,
            last_name=payload.last_name,
            phone=payload.phone,
            role_id=role.id,
        )
        self.db.add(user)
        self.db.flush()

        if role_enum == RoleName.PATIENT:
            self.db.add(Patient(user_id=user.id))
        elif role_enum == RoleName.PROVIDER:
            self.db.add(Provider(user_id=user.id))
        elif role_enum == RoleName.LAB:
            lab = self.db.query(Laboratory).filter(Laboratory.is_active.is_(True)).first()
            if lab:
                self.db.add(LaboratoryStaff(user_id=user.id, laboratory_id=lab.id, title="Staff"))
        elif role_enum == RoleName.INSURER:
            insurer = self.db.query(Insurer).filter(Insurer.is_active.is_(True)).first()
            if insurer:
                self.db.add(InsurerStaff(user_id=user.id, insurer_id=insurer.id, title="Reviewer"))

        self.db.commit()
        self.db.refresh(user)
        user = self.db.query(User).options(joinedload(User.role)).filter(User.id == user.id).one()

        token = create_access_token(str(user.id), {"email": user.email, "role": user.role.name.value})
        return TokenResponse(token=token, user=self._serialize_user(user))

    def get_user(self, user_id: uuid.UUID) -> Optional[UserRead]:
        user = (
            self.db.query(User)
            .options(joinedload(User.role))
            .filter(User.id == user_id, User.is_active.is_(True))
            .first()
        )
        if not user:
            return None
        return self._serialize_user(user)
