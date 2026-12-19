"""
Validadores reutilizáveis para entrada de dados nas rotas.

Design:
  - Cada validator retorna o valor CONVERTIDO (date, time, datetime, int, ...)
    ou levanta ValidationError.
  - ValidationError carrega status_code (padrão 400) — a rota ou o
    errorhandler global converte em {"erro": "..."}.
  - Mensagens de erro padronizadas: "O campo 'X' é obrigatório",
    "Formato inválido para 'X': ...", "O campo 'X' deve estar entre A e B".
  - Sem dependência de Flask — validators são testáveis em isolamento
    (o errorhandler global da app.py que liga isso ao HTTP).

Uso típico numa rota:
    from validators import (
        ValidationError, require_json_object, validate_required,
        validate_date, validate_time, validate_datetime, validate_int,
        validate_positive_number, validate_date_range,
    )

    data = request.get_json()
    require_json_object(data)
    validate_required(data, ["profissional_id", "data"])
    profissional_id = validate_int(data["profissional_id"], "profissional_id", min=1)
    dia = validate_date(data["data"], "data")
    ...
"""
from datetime import date, datetime, time
from typing import Any, Iterable, Optional

from utils.date_time import (
    DateTimeParseError,
    parse_date,
    parse_datetime,
    parse_time,
)


class ValidationError(ValueError):
    """
    Erro de validação de entrada. Carrega status_code para o handler HTTP.

    Herda de ValueError para que código que já captura ValueError continue
    funcionando (compatibilidade ampla).
    """

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


# ---------- Corpo / campos ----------

def require_json_object(data: Any, message: str = "Corpo da requisição deve ser um objeto JSON") -> None:
    """Garante que o corpo da requisição é um dict não vazio."""
    if not isinstance(data, dict):
        raise ValidationError(message)
    if not data:
        raise ValidationError("Corpo da requisição está vazio")


def validate_required(data: dict, fields: Iterable[str]) -> None:
    """
    Verifica presença de todos os campos obrigatórios.

    Considera campo ausente = chave não presente OU valor None. String vazia
    é considerada presente (o caller decide se vazia é inválido, via
    validação específica).

    Mensagem lista o primeiro campo faltante para feedback direto.
    """
    for field in fields:
        if field not in data or data[field] is None:
            raise ValidationError(f"O campo '{field}' é obrigatório")


# ---------- Datas / horas / datetimes ----------

def validate_date(value: Any, field_name: str = "data") -> date:
    """Converte para date. Aceita 'YYYY-MM-DD', date ou datetime."""
    try:
        return parse_date(value)
    except DateTimeParseError as e:
        raise ValidationError(f"Formato inválido para '{field_name}': {e}")


def validate_time(value: Any, field_name: str = "hora") -> time:
    """Converte para time. Aceita 'HH:MM', 'HH:MM:SS', time ou timedelta."""
    try:
        return parse_time(value)
    except DateTimeParseError as e:
        raise ValidationError(f"Formato inválido para '{field_name}': {e}")


def validate_datetime(value: Any, field_name: str = "data_hora") -> datetime:
    """Converte para datetime naive (microssegundos truncados)."""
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
    """Valida que inicio <= fim. Recebe objects date já parseados."""
    if inicio > fim:
        raise ValidationError(
            f"'{inicio_field}' não pode ser posterior a '{fim_field}'"
        )


# ---------- Números ----------

def validate_int(
    value: Any,
    field_name: str,
    min: Optional[int] = None,
    max: Optional[int] = None,
) -> int:
    """
    Converte para int com range opcional.

    Aceita: int, float que seja inteiro (ex: 5.0 vindo de JSON), string
    numérica (ex: '5' de query string).

    Rejeita: bool (que é subclass de int em Python — True viraria 1
    silenciosamente), float fracionário, string não numérica, None.
    """
    if value is None:
        raise ValidationError(f"O campo '{field_name}' é obrigatório")

    # bool é subclass de int — rejeitar antes do isinstance(value, int).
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
    """Converte para float estritamente > 0. Usado para preço, duração, etc."""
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
    