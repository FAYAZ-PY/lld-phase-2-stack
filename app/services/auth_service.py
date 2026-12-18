import os
from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import UUID

import bcrypt
import jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import PermissionDeniedException
from app.models.user import UserModel


ACCESS_TOKEN_EXPIRE_MINUTES = 480
JWT_ALGORITHM = "HS256"


class AuthService:
    @staticmethod
    def hash_password(password: str) -> str:
        password_hash = bcrypt.hashpw(
            password.encode("utf-8"),
            bcrypt.gensalt(),
        )
        return password_hash.decode("utf-8")

    @staticmethod
    def verify_password(password: str, password_hash: str) -> bool:
        return bcrypt.checkpw(
            password.encode("utf-8"),
            password_hash.encode("utf-8"),
        )

    @staticmethod
    def create_access_token(user_id: UUID, role: str) -> str:
        secret_key = os.environ.get("JWT_SECRET_KEY")
        if not secret_key:
            raise RuntimeError("JWT_SECRET_KEY environment variable must be set")

        expires_at = datetime.now(timezone.utc) + timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        )
        claims = {
            "sub": str(user_id),
            "role": role,
            "exp": expires_at,
        }
        return jwt.encode(claims, secret_key, algorithm=JWT_ALGORITHM)

    @staticmethod
    def validate_role_permission(
        user_role: str,
        required_roles: list[str],
    ) -> None:
        if user_role not in required_roles:
            raise PermissionDeniedException(
                user_id="CURRENT_USER",
                required_role=",".join(required_roles),
                action="EXECUTE_OPERATION",
            )

    async def authenticate_user(
        self,
        db: AsyncSession,
        email: str,
        password: str,
    ) -> Optional[UserModel]:
        result = await db.execute(
            select(UserModel).where(UserModel.email == email)
        )
        user = result.scalar_one_or_none()
        if user is None or not self.verify_password(
            password,
            user.password_hash,
        ):
            return None
        return user
