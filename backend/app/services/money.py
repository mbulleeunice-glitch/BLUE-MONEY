from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from app.utils.errors import ApiError

ZERO = Decimal("0")


def to_decimal(value, field: str = "amount") -> Decimal:
    if isinstance(value, bool) or value is None:
        raise ApiError("INVALID_AMOUNT", f"Le champ {field} est invalide.", 422)
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ApiError("INVALID_AMOUNT", f"Le champ {field} est invalide.", 422) from None
    if not result.is_finite():
        raise ApiError("INVALID_AMOUNT", f"Le champ {field} est invalide.", 422)
    return result


def normalize_amount(value, currency) -> Decimal:
    amount = to_decimal(value)
    quantum = Decimal(1).scaleb(-currency.decimal_places)
    quantized = amount.quantize(quantum, rounding=ROUND_HALF_UP)
    if quantized != amount:
        raise ApiError(
            "INVALID_AMOUNT",
            f"Le montant doit etre exprime avec {currency.decimal_places} decimale(s) pour {currency.code}.",
            422,
        )
    if quantized <= ZERO:
        raise ApiError("INVALID_AMOUNT", "Le montant doit etre strictement positif.", 422)
    return quantized


def format_amount(amount: Decimal, decimal_places: int) -> str:
    quantum = Decimal(1).scaleb(-decimal_places)
    return str(amount.quantize(quantum, rounding=ROUND_HALF_UP))
