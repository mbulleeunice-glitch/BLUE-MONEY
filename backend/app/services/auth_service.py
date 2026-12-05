from threading import Lock

from app.security.password import hash_password, verify_password
from app.utils.errors import ApiError


class AuthRepository:
    def __init__(self):
        self.users: dict[str, dict] = {}
        self.lock = Lock()

    def register(self, full_name: str, phone: str, password: str) -> dict:
        if len(full_name.strip()) < 2:
            raise ApiError("INVALID_FULL_NAME", "Le nom complet doit contenir au moins 2 caracteres.", 422)
        if len(password) < 8:
            raise ApiError("INVALID_PASSWORD", "Le mot de passe doit contenir au moins 8 caracteres.", 422)

        normalized_phone = normalize_phone(phone)

        with self.lock:
            if normalized_phone in self.users:
                raise ApiError("PHONE_ALREADY_USED", "Ce numero de telephone est deja utilise.", 409)

            user = {
                "full_name": full_name.strip(),
                "phone": normalized_phone,
                "password_hash": hash_password(password),
            }
            self.users[normalized_phone] = user

        return public_user(user)

    def authenticate(self, phone: str, password: str) -> dict:
        normalized_phone = normalize_phone(phone)

        with self.lock:
            user = self.users.get(normalized_phone)

        if user is None or not verify_password(user["password_hash"], password):
            raise ApiError("INVALID_CREDENTIALS", "Telephone ou mot de passe incorrect.", 401)

        return public_user(user)


def normalize_phone(phone: str) -> str:
    if not isinstance(phone, str):
        raise ApiError("INVALID_PHONE", "Le numero de telephone est invalide.", 422)

    normalized = phone.strip().replace(" ", "").replace("-", "")
    if normalized.startswith("00"):
        normalized = "+" + normalized[2:]

    if not normalized.startswith("+") or len(normalized) < 8:
        raise ApiError("INVALID_PHONE", "Utilisez un numero au format international, par exemple +237...", 422)

    digits = normalized[1:].replace(".", "")
    if not digits.isdigit():
        raise ApiError("INVALID_PHONE", "Le numero de telephone est invalide.", 422)

    return "+" + digits


def public_user(user: dict) -> dict:
    return {
        "full_name": user["full_name"],
        "phone": user["phone"],
    }
