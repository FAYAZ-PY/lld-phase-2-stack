import unittest

from app.services.auth_service import AuthService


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
