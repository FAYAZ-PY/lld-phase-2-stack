import bcrypt


class AuthService:
    @staticmethod
    def hash_password(password: str) -> str:
        password_hash = bcrypt.hashpw(
            password.encode("utf-8"),
            bcrypt.gensalt(),
        )
        return password_hash.decode("utf-8")
