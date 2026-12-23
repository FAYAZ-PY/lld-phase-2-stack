import asyncio
import os
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from uuid import UUID

import jwt

from app.core.exceptions import PermissionDeniedException
from app.services.auth_service import AuthService


class AccessTokenTests(unittest.TestCase):
    def test_creates_hs256_token_with_user_role_and_eight_hour_expiry(self) -> None:
        user_id = UUID("11111111-1111-1111-1111-111111111111")
        role = "Developer"
        secret_key = "test-jwt-secret-key-for-unit-tests"
        issued_before = datetime.now(timezone.utc)

        with patch.dict(os.environ, {"JWT_SECRET_KEY": secret_key}):
            token = AuthService.create_access_token(user_id, role)

        issued_after = datetime.now(timezone.utc)
        header = jwt.get_unverified_header(token)
        claims = jwt.decode(token, secret_key, algorithms=["HS256"])
        expires_at = datetime.fromtimestamp(claims["exp"], timezone.utc)
        earliest_expiry = issued_before + timedelta(minutes=480) - timedelta(
            seconds=1
        )
        latest_expiry = issued_after + timedelta(minutes=480)

        self.assertEqual(header["alg"], "HS256")
        self.assertEqual(claims["sub"], str(user_id))
        self.assertEqual(claims["role"], role)
        self.assertGreaterEqual(expires_at, earliest_expiry)
        self.assertLessEqual(expires_at, latest_expiry)

    def test_requires_jwt_secret_key_environment_variable(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "JWT_SECRET_KEY"):
                AuthService.create_access_token(
                    UUID("11111111-1111-1111-1111-111111111111"),
                    "Developer",
                )


class AuthQueryResult:
    def __init__(self, value):
        self.value = value

    def scalar_one_or_none(self):
        return self.value


class AuthAsyncSession:
    def __init__(self, user):
        self.user = user
        self.statement = None

    async def execute(self, statement):
        self.statement = statement
        return AuthQueryResult(self.user)


class PasswordHashingTests(unittest.TestCase):
    def test_hashes_password_with_bcrypt(self) -> None:
        password = "correct horse battery staple"

        password_hash = AuthService.hash_password(password)

        self.assertTrue(password_hash.startswith("$2"))
        self.assertNotEqual(password_hash, password)


class PasswordVerificationTests(unittest.TestCase):
    def test_verifies_matching_and_non_matching_passwords(self) -> None:
        password = "correct horse battery staple"
        password_hash = AuthService.hash_password(password)

        self.assertTrue(AuthService.verify_password(password, password_hash))
        self.assertFalse(
            AuthService.verify_password("incorrect password", password_hash)
        )


class UserAuthenticationTests(unittest.TestCase):
    def test_returns_user_for_valid_credentials(self) -> None:
        async def run_test():
            password = "correct horse battery staple"
            user = type(
                "User",
                (),
                {
                    "id": UUID("11111111-1111-1111-1111-111111111111"),
                    "email": "user@example.com",
                    "password_hash": AuthService.hash_password(password),
                },
            )()
            db = AuthAsyncSession(user)

            authenticated_user = await AuthService().authenticate_user(
                db=db,
                email="user@example.com",
                password=password,
            )

            self.assertIs(authenticated_user, user)
            self.assertIsNotNone(db.statement)

        asyncio.run(run_test())

    def test_returns_no_user_when_email_is_unknown(self) -> None:
        async def run_test():
            db = AuthAsyncSession(None)

            authenticated_user = await AuthService().authenticate_user(
                db=db,
                email="unknown@example.com",
                password="any password",
            )

            self.assertIsNone(authenticated_user)

        asyncio.run(run_test())

    def test_returns_no_user_when_password_is_incorrect(self) -> None:
        async def run_test():
            password = "correct horse battery staple"
            user = type(
                "User",
                (),
                {
                    "id": UUID("11111111-1111-1111-1111-111111111111"),
                    "email": "user@example.com",
                    "password_hash": AuthService.hash_password(password),
                },
            )()
            db = AuthAsyncSession(user)

            authenticated_user = await AuthService().authenticate_user(
                db=db,
                email="user@example.com",
                password="incorrect password",
            )

            self.assertIsNone(authenticated_user)

        asyncio.run(run_test())


class RoleAuthorizationTests(unittest.TestCase):
    def test_allows_user_when_role_is_required(self) -> None:
        result = AuthService.validate_role_permission(
            user_role="Developer",
            required_roles=["Developer", "Scrum Master"],
        )

        self.assertIsNone(result)

    def test_denies_user_when_role_is_not_required_and_reports_context(self) -> None:
        required_roles = ["Product Owner", "Scrum Master"]

        with self.assertRaises(PermissionDeniedException) as context:
            AuthService.validate_role_permission(
                user_role="Developer",
                required_roles=required_roles,
            )

        self.assertEqual(
            context.exception.details["required_role"],
            ",".join(required_roles),
        )
        self.assertEqual(
            context.exception.details["action"],
            "EXECUTE_OPERATION",
        )
