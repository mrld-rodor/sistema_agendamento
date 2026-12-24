"""Smoke test dos validators. Rodar: pytest tests/test_validators_smoke.py -v"""
from datetime import date, time, datetime

import pytest

from validators import (
    ValidationError,
    require_json_object,
    validate_required,
    validate_date,
    validate_time,
    validate_datetime,
    validate_date_range,
    validate_int,
    validate_positive_number,
)


# ---------- require_json_object ----------

def test_require_json_object_ok():
    require_json_object({"a": 1})  # não levanta


@pytest.mark.parametrize("bad", [None, "str", 123, [1, 2]])
def test_require_json_object_nao_dict(bad):
    with pytest.raises(ValidationError):
        require_json_object(bad)


def test_require_json_object_vazio():
    with pytest.raises(ValidationError, match="vazio"):
        require_json_object({})


# ---------- validate_required ----------

def test_validate_required_ok():
    validate_required({"a": 1, "b": "x"}, ["a", "b"])


def test_validate_required_faltando():
    with pytest.raises(ValidationError, match="'b' é obrigatório"):
        validate_required({"a": 1}, ["a", "b"])


def test_validate_required_none():
    with pytest.raises(ValidationError, match="'b' é obrigatório"):
        validate_required({"a": 1, "b": None}, ["a", "b"])


# ---------- validate_date ----------

def test_validate_date_str():
    assert validate_date("2024-05-10") == date(2024, 5, 10)


def test_validate_date_invalido():
    with pytest.raises(ValidationError, match="'data'"):
        validate_date("10/05/2024")


# ---------- validate_time ----------

def test_validate_time_hhmm():
    assert validate_time("14:30") == time(14, 30)


def test_validate_time_hhmmss():
    assert validate_time("14:30:00") == time(14, 30)


def test_validate_time_invalido():
    with pytest.raises(ValidationError, match="'hora'"):
        validate_time("25:99")


# ---------- validate_datetime ----------

def test_validate_datetime_iso():
    assert validate_datetime("2024-05-10T14:30:00") == datetime(2024, 5, 10, 14, 30)


def test_validate_datetime_trunca_microssegundos():
    assert validate_datetime("2024-05-10T14:30:00.999999") == datetime(2024, 5, 10, 14, 30)


# ---------- validate_date_range ----------

def test_validate_date_range_ok():
    validate_date_range(date(2024, 5, 10), date(2024, 5, 12))


def test_validate_date_range_invertido():
    with pytest.raises(ValidationError, match="posterior"):
        validate_date_range(date(2024, 5, 12), date(2024, 5, 10))


# ---------- validate_int ----------

def test_validate_int_ok():
    assert validate_int(5, "x") == 5
    assert validate_int("5", "x") == 5
    assert validate_int(5.0, "x") == 5


def test_validate_int_bool_rejeitado():
    with pytest.raises(ValidationError):
        validate_int(True, "x")


def test_validate_int_float_fracionario_rejeitado():
    with pytest.raises(ValidationError):
        validate_int(5.7, "x")


def test_validate_int_range_min():
    with pytest.raises(ValidationError, match="maior ou igual a 1"):
        validate_int(0, "x", min=1)


def test_validate_int_range_max():
    with pytest.raises(ValidationError, match="menor ou igual a 6"):
        validate_int(7, "x", max=6)


def test_validate_int_none():
    with pytest.raises(ValidationError, match="obrigatório"):
        validate_int(None, "x")


# ---------- validate_positive_number ----------

def test_validate_positive_number_ok():
    assert validate_positive_number("30", "duracao") == 30.0
    assert validate_positive_number(15, "duracao") == 15.0


def test_validate_positive_number_zero():
    with pytest.raises(ValidationError, match="maior que zero"):
        validate_positive_number(0, "duracao")


def test_validate_positive_number_negativo():
    with pytest.raises(ValidationError, match="maior que zero"):
        validate_positive_number(-1, "duracao")


# ---------- validate_string ----------

def test_validate_string_ok():
    from validators import validate_string
    assert validate_string("João", "nome") == "João"


def test_validate_string_vazio_rejeita():
    from validators import validate_string
    with pytest.raises(ValidationError, match="vazio"):
        validate_string("", "nome")


def test_validate_string_so_whitespace_rejeita():
    from validators import validate_string
    with pytest.raises(ValidationError, match="vazio"):
        validate_string("   ", "nome")


def test_validate_string_allow_empty():
    from validators import validate_string
    assert validate_string("", "descricao", allow_empty=True) == ""


def test_validate_string_nao_string():
    from validators import validate_string
    with pytest.raises(ValidationError, match="string"):
        validate_string(123, "nome")


def test_validate_string_max_length():
    from validators import validate_string
    with pytest.raises(ValidationError, match="máximo"):
        validate_string("a" * 201, "nome", max_length=200)


def test_validate_email_ok():
    from validators import validate_email
    assert validate_email("ana@example.com", "email") == "ana@example.com"


def test_validate_email_invalido():
    from validators import validate_email
    with pytest.raises(ValidationError, match="email"):
        validate_email("nao-e-email", "email")