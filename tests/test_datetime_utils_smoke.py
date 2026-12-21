"""Smoke test dos helpers de datetime. Rodar: pytest tests/test_datetime_utils_smoke.py -v"""
from datetime import datetime, date, time, timedelta

from utils.datetime_utils import (
    parse_datetime, parse_date, parse_time,
    serialize_datetime, serialize_date, serialize_time,
    td_to_time, td_to_hhmm, td_to_hhmmss,
)


def test_parse_datetime_iso():
    assert parse_datetime("2024-05-10T14:30:00") == datetime(2024, 5, 10, 14, 30)


def test_parse_datetime_space_separator():
    assert parse_datetime("2024-05-10 14:30:00") == datetime(2024, 5, 10, 14, 30)


def test_parse_datetime_with_microseconds():
    assert parse_datetime("2024-05-10T14:30:00.123456") == datetime(2024, 5, 10, 14, 30)


def test_serialize_datetime_strips_microseconds():
    assert serialize_datetime(datetime(2024, 5, 10, 14, 30)) == "2024-05-10T14:30:00"


def test_serialize_date():
    assert serialize_date(date(2024, 5, 10)) == "2024-05-10"


def test_serialize_time():
    assert serialize_time(time(14, 30)) == "14:30"


def test_parse_date():
    assert parse_date("2024-05-10") == date(2024, 5, 10)


def test_parse_time():
    assert parse_time("14:30") == time(14, 30)


def test_td_to_time():
    assert td_to_time(timedelta(hours=14, minutes=30)) == time(14, 30)


def test_td_to_hhmm_zero_padded():
    assert td_to_hhmm(timedelta(hours=8, minutes=5)) == "08:05"


def test_td_to_hhmmss_zero_padded():
    assert td_to_hhmmss(timedelta(hours=8, minutes=5, seconds=3)) == "08:05:03"

def test_parse_datetime_truncates_microseconds():
    """Parse trunca microssegundos (regra: o que entra = o que sai)."""
    dt = parse_datetime("2024-05-10T14:30:00.999999")
    assert dt == datetime(2024, 5, 10, 14, 30, 0)
    assert dt.microsecond == 0


def test_parse_datetime_datetime_input_truncates_microseconds():
    """parse_datetime aceita datetime e também trunca microssegundos."""
    entrada = datetime(2024, 5, 10, 14, 30, 0, 500000)
    assert parse_datetime(entrada) == datetime(2024, 5, 10, 14, 30, 0)