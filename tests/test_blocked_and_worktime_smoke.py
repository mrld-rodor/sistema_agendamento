"""Smoke test A8 (idempotência em bloquear_dia) e A10 (sobreposição em horarios_trabalho)."""
from datetime import time
import pytest

from dao.blocked_dao import BloqueioDAO
from dao.worktime_dao import HorariosTrabalhoDAO
import utils.db as db_module  # não é o import certo, mas ajustamos abaixo


class FakeCursor:
    def __init__(self, results):
        self.results = list(results)
        self.call_idx = 0
        self.lastrowid = None
        self.executed = []

    def execute(self, sql, params=None):
        self.executed.append((sql, params))

    def fetchone(self):
        r = self.results[self.call_idx] if self.call_idx < len(self.results) else None
        self.call_idx += 1
        return r

    def close(self):
        pass


class FakeConn:
    def __init__(self, cursor):
        self._cursor = cursor
        self.committed = False
        self.rolledback = False
        self.closed = False

    def cursor(self, dictionary=False):
        return self._cursor

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolledback = True

    def close(self):
        self.closed = True


@pytest.fixture
def mock_conn(monkeypatch):
    def _setup(cursor_results):
        cur = FakeCursor(cursor_results)
        conn = FakeConn(cur)
        monkeypatch.setattr('dao.blocked_dao.get_connection', lambda: conn)
        monkeypatch.setattr('dao.worktime_dao.get_connection', lambda: conn)
        return cur, conn

    return _setup


# ---------- A8: bloquear_dia ----------

def test_a8_bloquear_dia_cria_quando_nao_existe(mock_conn):
    cur, conn = mock_conn([None])  # SELECT retorna None
    cur.lastrowid = 42

    resultado = BloqueioDAO.bloquear_dia(1, '2024-05-10', 'feriado')
    assert resultado == 42
    assert conn.committed is True

    inserts = [s for s, _ in cur.executed if 'INSERT' in s]
    assert len(inserts) == 1


def test_a8_bloquear_dia_idempotente_nao_duplica(mock_conn):
    cur, conn = mock_conn([{'id': 99}])  # SELECT retorna existente

    resultado = BloqueioDAO.bloquear_dia(1, '2024-05-10', 'feriado')
    assert resultado == 99
    assert conn.committed is False  # sem INSERT, sem commit

    inserts = [s for s, _ in cur.executed if 'INSERT' in s]
    assert len(inserts) == 0


def test_a8_bloquear_dia_datas_diferentes_ambas_criam(mock_conn):
    cur, conn = mock_conn([None, None])
    cur.lastrowid = 1

    r1 = BloqueioDAO.bloquear_dia(1, '2024-05-10', 'a')
    r2 = BloqueioDAO.bloquear_dia(1, '2024-05-11', 'b')
    assert r1 == 1
    # Nota: fake lastrowid é fixo, ambos retornam 1; o importante é 2 INSERTs
    inserts = [s for s, _ in cur.executed if 'INSERT' in s]
    assert len(inserts) == 2


# ---------- A10: horarios_trabalho.criar ----------

def test_a10_sobreposicao_rejeita(mock_conn):
    cur, conn = mock_conn([{'id': 1, 'hora_inicio': '08:00:00', 'hora_fim': '12:00:00'}])

    with pytest.raises(ValueError, match="Sobreposição"):
        HorariosTrabalhoDAO.criar(1, 0, '10:00', '14:00')

    inserts = [s for s, _ in cur.executed if 'INSERT' in s]
    assert len(inserts) == 0
    assert conn.rolledback is True


def test_a10_adjacente_aceita(mock_conn):
    cur, conn = mock_conn([None])  # sem conflito
    cur.lastrowid = 42

    novo_id = HorariosTrabalhoDAO.criar(1, 0, '12:00', '14:00')
    assert novo_id == 42
    assert conn.committed is True


def test_a10_identico_rejeita(mock_conn):
    cur, conn = mock_conn([{'id': 1, 'hora_inicio': '08:00:00', 'hora_fim': '12:00:00'}])

    with pytest.raises(ValueError, match="Sobreposição"):
        HorariosTrabalhoDAO.criar(1, 0, '08:00', '12:00')


def test_a10_dias_diferentes_aceita(mock_conn):
    """Mesmo horário em dias diferentes não conflita — SQL filtra por dia_semana."""
    cur, conn = mock_conn([None])
    cur.lastrowid = 5

    novo_id = HorariosTrabalhoDAO.criar(1, 1, '08:00', '12:00')
    assert novo_id == 5


def test_a10_hora_inicio_maior_que_fim_rejeita(mock_conn):
    cur, conn = mock_conn([])  # não deve nem chamar SELECT

    with pytest.raises(ValueError, match="anterior"):
        HorariosTrabalhoDAO.criar(1, 0, '14:00', '12:00')

    # Nenhuma query executada — validação acontece antes de tocar no banco
    assert len(cur.executed) == 0


def test_a10_sql_sobreposicao_params_corretos(mock_conn):
    """
    Valida que o SQL de sobreposição recebe os params na ordem correta:
    (profissional_id, dia_semana, hora_fim_novo, hora_inicio_novo).
    Inversão importante: WHERE hora_inicio < NOVO_FIM AND hora_fim > NOVO_INICIO.
    """
    cur, conn = mock_conn([None])
    cur.lastrowid = 1

    HorariosTrabalhoDAO.criar(7, 3, '10:00', '14:00')

    selects = [(s, p) for s, p in cur.executed if 'SELECT' in s and 'horarios_trabalho' in s]
    assert len(selects) == 1
    sql, params = selects[0]
    assert params == (7, 3, time(14, 0), time(10, 0))