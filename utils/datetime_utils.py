"""
Helpers de data/hora — padronizam parsing e serialização em toda a aplicação.

Estratégia de timezone: NAIVE LOCAL.
  - Não há conversão de fuso.
  - Espera-se que o servidor Flask e o MySQL rodem no fuso horário do negócio
    (ex: Europe/Lisbon, America/Sao_Paulo).
  - Entradas com tzinfo são aceitas, mas o tzinfo é removido silenciosamente
    (evita "can't compare offset-naive and offset-aware" em comparações no backend).

Regras de parsing/serialização:
  - datetime -> 'YYYY-MM-DDTHH:MM:SS' (sem microssegundos; compatível com JS Date
    em todos os browsers, contornando o bug conhecido de Firefox/Safari).
  - date     -> 'YYYY-MM-DD'.
  - time     -> 'HH:MM'.
  - timedelta (vindo do MySQL TIME) -> time via td_to_time().
"""
from datetime import datetime, date, time, timedelta
from typing import Optional, Union


class DateTimeParseError(ValueError):
    """Lançada quando um valor não pode ser convertido para datetime/date/time."""


# Formatos aceitos além de ISO 8601 (tratado por fromisoformat).
_FALLBACK_DT_FORMATS = (
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%dT%H:%M",
)
_FALLBACK_TIME_FORMATS = ("%H:%M:%S", "%H:%M")


# ---------- Parsers ----------

def parse_datetime(value: Union[str, datetime]) -> datetime:
    """
    Converte string ou datetime para datetime NAIVE (sem timezone).

    Trunca microssegundos para segundos: MySQL DATETIME (precisão padrão)
    arredonda microssegundos — '14:30:00.5' viraria '14:30:01' no banco,
    causando divergência entre valor em memória e valor persistido.
    Truncar no parse garante consistência: o que entra = o que sai.

    Aceita ISO 8601 e formatos comuns:
      'YYYY-MM-DD HH:MM:SS', 'YYYY-MM-DD HH:MM',
      'YYYY-MM-DDTHH:MM:SS', 'YYYY-MM-DDTHH:MM'.

    Levanta DateTimeParseError se não conseguir converter.
    """
    if isinstance(value, datetime):
        dt = value.replace(tzinfo=None) if value.tzinfo else value
        return dt.replace(microsecond=0)
    if not isinstance(value, str):
        raise DateTimeParseError(
            f"Esperado string ou datetime, recebido {type(value).__name__}"
        )

    try:
        dt = datetime.fromisoformat(value)
        # Strip de tzinfo: estratégia naive-local (ver docstring do módulo).
        if dt.tzinfo is not None:
            dt = dt.replace(tzinfo=None)
        # Trunca microssegundos: ver docstring.
        return dt.replace(microsecond=0)
    except ValueError:
        pass

    for fmt in _FALLBACK_DT_FORMATS:
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue

    raise DateTimeParseError(f"Formato de data/hora inválido: {value!r}")


def parse_date(value: Union[str, date, datetime]) -> date:
    """Converte string 'YYYY-MM-DD', datetime ou date para date."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if not isinstance(value, str):
        raise DateTimeParseError(
            f"Esperado string, date ou datetime, recebido {type(value).__name__}"
        )
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        raise DateTimeParseError(
            f"Formato de data inválido (esperado YYYY-MM-DD): {value!r}"
        )


def parse_time(value: Union[str, time, timedelta]) -> time:
    """Converte string 'HH:MM'/'HH:MM:SS', time ou timedelta para time."""
    if isinstance(value, time):
        return value
    if isinstance(value, timedelta):
        return td_to_time(value)
    if not isinstance(value, str):
        raise DateTimeParseError(
            f"Esperado string, time ou timedelta, recebido {type(value).__name__}"
        )
    for fmt in _FALLBACK_TIME_FORMATS:
        try:
            return datetime.strptime(value, fmt).time()
        except ValueError:
            continue
    raise DateTimeParseError(
        f"Formato de hora inválido (esperado HH:MM ou HH:MM:SS): {value!r}"
    )


# ---------- Serializers ----------

def serialize_datetime(dt: Optional[datetime]) -> Optional[str]:
    """
    Serializa datetime para 'YYYY-MM-DDTHH:MM:SS' (sem microssegundos).

    Motivo: Flask serializa datetime via isoformat(), que inclui microssegundos
    (ex: '2024-05-10T14:00:00.123456'). Firefox/Safari historicamente rejeitam
    esse formato em new Date(...), causando Invalid Date no frontend.
    Truncar para segundos resolve em todos os browsers.
    """
    if dt is None:
        return None
    return dt.strftime("%Y-%m-%dT%H:%M:%S")


def serialize_date(d: Optional[Union[date, datetime]]) -> Optional[str]:
    """Serializa date (ou datetime) para 'YYYY-MM-DD'."""
    if d is None:
        return None
    if isinstance(d, datetime):
        d = d.date()
    return d.strftime("%Y-%m-%d")


def serialize_time(t: Optional[time]) -> Optional[str]:
    """Serializa time para 'HH:MM'."""
    if t is None:
        return None
    return t.strftime("%H:%M")


# ---------- Timedelta helpers (MySQL TIME chega como timedelta) ----------

def td_to_time(td: Union[timedelta, time]) -> time:
    """Converte timedelta (ou repassa time) para datetime.time."""
    if isinstance(td, time):
        return td
    total_seconds = int(td.total_seconds())
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60
    return time(hours, minutes, seconds)


def td_to_hhmm(td: Optional[Union[timedelta, time]]) -> Optional[str]:
    """Converte timedelta (ou time) para 'HH:MM' zero-padded."""
    if td is None:
        return None
    if isinstance(td, time):
        return td.strftime("%H:%M")
    total_seconds = int(td.total_seconds())
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    return f"{hours:02d}:{minutes:02d}"


def td_to_hhmmss(td: Optional[Union[timedelta, time]]) -> Optional[str]:
    """Converte timedelta (ou time) para 'HH:MM:SS' zero-padded."""
    if td is None:
        return None
    if isinstance(td, time):
        return td.strftime("%H:%M:%S")
    total_seconds = int(td.total_seconds())
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"