import asyncio
import unittest
from uuid import UUID

from app.services.auth_service import AuthService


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
