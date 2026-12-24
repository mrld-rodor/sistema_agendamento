"""
Validadores reutilizáveis para entrada de dados nas rotas.
"""
from datetime import date, datetime, time
from typing import Any, Iterable, Optional
import re as _re    

from utils.datetime_utils import (
    DateTimeParseError,
    parse_date,
    parse_datetime,
    parse_time,
)


class ValidationError(ValueError):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


# ---------- Corpo / campos ----------

def require_json_object(data: Any, message: str = "Corpo da requisição deve ser um objeto JSON") -> None:
    if not isinstance(data, dict):
        raise ValidationError(message)
    if not data:
        raise ValidationError("Corpo da requisição está vazio")


def validate_required(data: dict, fields: Iterable[str]) -> None:
    for field in fields:
        if field not in data or data[field] is None:
            raise ValidationError(f"O campo '{field}' é obrigatório")


# ---------- Datas / horas / datetimes ----------

def validate_date(value: Any, field_name: str = "data") -> date:
    try:
        return parse_date(value)
    except DateTimeParseError as e:
        raise ValidationError(f"Formato inválido para '{field_name}': {e}")


def validate_time(value: Any, field_name: str = "hora") -> time:
    try:
        return parse_time(value)
    except DateTimeParseError as e:
        raise ValidationError(f"Formato inválido para '{field_name}': {e}")


def validate_datetime(value: Any, field_name: str = "data_hora") -> datetime:
    try:
        return parse_datetime(value)
    except DateTimeParseError as e:
        raise ValidationError(f"Formato inválido para '{field_name}': {e}")


def validate_date_range(
    inicio: date,
    fim: date,
    inicio_field: str = "data_inicio",
    fim_field: str = "data_fim",
) -> None:
    if inicio > fim:
        raise ValidationError(
            f"'{inicio_field}' não pode ser posterior a '{fim_field}'"
        )


def validate_time_range(
    inicio: time,
    fim: time,
    inicio_field: str = "hora_inicio",
    fim_field: str = "hora_fim",
) -> None:
    if inicio >= fim:
        raise ValidationError(
            f"'{inicio_field}' deve ser anterior a '{fim_field}'"
        )


# ---------- Números ----------

def validate_int(
    value: Any,
    field_name: str,
    min: Optional[int] = None,
    max: Optional[int] = None,
) -> int:
    if value is None:
        raise ValidationError(f"O campo '{field_name}' é obrigatório")

    if isinstance(value, bool):
        raise ValidationError(
            f"O campo '{field_name}' deve ser um número inteiro"
        )

    n: int
    if isinstance(value, int):
        n = value
    elif isinstance(value, float):
        if not value.is_integer():
            raise ValidationError(
                f"O campo '{field_name}' deve ser um número inteiro"
            )
        n = int(value)
    elif isinstance(value, str):
        try:
            n = int(value)
        except ValueError:
            raise ValidationError(
                f"O campo '{field_name}' deve ser um número inteiro"
            )
    else:
        raise ValidationError(
            f"O campo '{field_name}' deve ser um número inteiro"
        )

    if min is not None and n < min:
        raise ValidationError(
            f"O campo '{field_name}' deve ser maior ou igual a {min}"
        )
    if max is not None and n > max:
        raise ValidationError(
            f"O campo '{field_name}' deve ser menor ou igual a {max}"
        )
    return n


def validate_positive_number(value: Any, field_name: str) -> float:
    if value is None:
        raise ValidationError(f"O campo '{field_name}' é obrigatório")

    if isinstance(value, bool):
        raise ValidationError(
            f"O campo '{field_name}' deve ser um número positivo"
        )

    try:
        n = float(value)
    except (TypeError, ValueError):
        raise ValidationError(
            f"O campo '{field_name}' deve ser um número positivo"
        )

    if n <= 0:
        raise ValidationError(
            f"O campo '{field_name}' deve ser maior que zero"
        )
    return n

def validate_string(
    value: Any,
    field_name: str,
    allow_empty: bool = False,
    max_length: Optional[int] = None,
) -> str:
    """
    Valida que value é string.

    - allow_empty=False (default): rejeita "" e "   " (só whitespace).
    - max_length: rejeita string maior que N caracteres.

    Retorna a string sem modificação (não faz strip — preserva dado do usuário).
    """
    if value is None:
        raise ValidationError(f"O campo '{field_name}' é obrigatório")

    if not isinstance(value, str):
        raise ValidationError(
            f"O campo '{field_name}' deve ser uma string"
        )

    if not allow_empty and not value.strip():
        raise ValidationError(
            f"O campo '{field_name}' não pode estar vazio"
        )

    if max_length is not None and len(value) > max_length:
        raise ValidationError(
            f"O campo '{field_name}' deve ter no máximo {max_length} caracteres"
        )

    return value


_EMAIL_RE = _re.compile(r'^[^\s@]+@[^\s@]+\.[^\s@]+$')


def validate_email(value: Any, field_name: str = "email", max_length: int = 200) -> str:
    """
    Valida formato de email (regex simples: algo@algo.algo).
    Rejeita vazio, sem @, sem domínio, espaços.
    """
    s = validate_string(value, field_name, max_length=max_length)
    if not _EMAIL_RE.match(s):
        raise ValidationError(f"Formato inválido para '{field_name}'")
    return s