import unittest

from app.services.auth_service import AuthService


class PasswordHashingTests(unittest.TestCase):
    def test_hashes_password_with_bcrypt(self) -> None:
        password = "correct horse battery staple"

        password_hash = AuthService.hash_password(password)

        self.assertTrue(password_hash.startswith("$2"))
        self.assertNotEqual(password_hash, password)
