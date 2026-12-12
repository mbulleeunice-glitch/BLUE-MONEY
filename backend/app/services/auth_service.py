from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import User
from app.models.constants import AccountStatus, RoleCode
from app.repositories.user_repository import UserRepository
from app.repositories.wallet_repository import WalletRepository
from app.security.password import hash_password, verify_password
from app.services.reference_data import ensure_reference_data
from app.utils.errors import ApiError
from app.utils.phone import normalize_phone

__all__ = ["AuthRepository", "normalize_phone", "public_user"]


class AuthRepository:
    """Database-backed authentication and registration service."""

    def __init__(self):
        self.users = UserRepository()
        self.wallets = WalletRepository()

    def register(
        self,
        full_name: str,
        phone: str,
        password: str,
        email: str | None = None,
    ) -> User:
        cleaned_name = (full_name or "").strip()
        if len(cleaned_name) < 2:
            raise ApiError(
                "INVALID_FULL_NAME",
                "Le nom complet doit contenir au moins 2 caracteres.",
                422,
            )
        if not isinstance(password, str) or len(password) < 8:
            raise ApiError(
                "INVALID_PASSWORD",
                "Le mot de passe doit contenir au moins 8 caracteres.",
                422,
            )

        normalized_phone = normalize_phone(phone)
        cleaned_email = (email or "").strip().lower() or None
        if cleaned_email is not None and "@" not in cleaned_email:
            raise ApiError("INVALID_EMAIL", "L'adresse email est invalide.", 422)

        if self.users.get_by_phone(normalized_phone) is not None:
            raise ApiError(
                "PHONE_ALREADY_USED",
                "Ce numero de telephone est deja utilise.",
                409,
            )
        if cleaned_email is not None and self.users.get_by_email(cleaned_email) is not None:
            raise ApiError("EMAIL_ALREADY_USED", "Cette adresse email est deja utilisee.", 409)

        try:
            ensure_reference_data()
            user = self.users.create(
                full_name=cleaned_name,
                phone_e164=normalized_phone,
                password_hash=hash_password(password),
                email=cleaned_email,
            )
            self.users.assign_role(user, RoleCode.CUSTOMER)
            self.wallets.create_for_user(user.id)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise ApiError(
                "PHONE_ALREADY_USED",
                "Ce numero de telephone est deja utilise.",
                409,
            ) from None

        return user

    def authenticate(self, phone: str, password: str) -> User:
        normalized_phone = normalize_phone(phone)
        user = self.users.get_by_phone(normalized_phone)

        if user is None or not verify_password(user.password_hash, password):
            raise ApiError("INVALID_CREDENTIALS", "Telephone ou mot de passe incorrect.", 401)

        if user.account_status != AccountStatus.ACTIVE:
            raise ApiError("ACCOUNT_INACTIVE", "Ce compte n'est pas actif.", 403)

        return user

    def get_by_phone(self, phone: str) -> User | None:
        return self.users.get_by_phone(phone)


def public_user(user: User) -> dict:
    return {
        "full_name": user.full_name,
        "phone": user.phone_e164,
    }
