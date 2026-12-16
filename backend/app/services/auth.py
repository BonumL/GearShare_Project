from app.core.exceptions import EmailDejaUtilise
from app.core.security import hash_password, verify_password
from app.models.user import User
from app.repositories.user import UserRepository


class AuthService:
    def __init__(self, repository: UserRepository) -> None:
        self.repository = repository

    def register(
        self,
        *,
        email: str,
        password: str,
        display_name: str,
    ) -> User:
        if self.repository.get_by_email(email) is not None:
            raise EmailDejaUtilise("Cette adresse email est déjà utilisée")

        return self.repository.add(
            email=email,
            password_hash=hash_password(password),
            display_name=display_name,
        )
    
    def authenticate(self, *, email: str, password: str) -> User | None:
        user = self.repository.get_by_email(email)
        if user is None or not verify_password(password, user.password_hash):
            return None
        return user
