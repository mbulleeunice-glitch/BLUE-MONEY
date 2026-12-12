from app.utils.errors import ApiError


def normalize_phone(phone: str) -> str:
    """Normalise a phone number to the E.164-like ``+237...`` form used by the API."""
    if not isinstance(phone, str):
        raise ApiError("INVALID_PHONE", "Le numero de telephone est invalide.", 422)

    normalized = phone.strip().replace(" ", "").replace("-", "")
    if normalized.startswith("00"):
        normalized = "+" + normalized[2:]

    if not normalized.startswith("+") or len(normalized) < 8:
        raise ApiError(
            "INVALID_PHONE",
            "Utilisez un numero au format international, par exemple +237...",
            422,
        )

    digits = normalized[1:].replace(".", "")
    if not digits.isdigit():
        raise ApiError("INVALID_PHONE", "Le numero de telephone est invalide.", 422)

    return "+" + digits
