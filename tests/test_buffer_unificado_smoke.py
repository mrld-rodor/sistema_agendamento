"""Smoke test A3+A4 — buffer unificado e consistência verificar vs calcular."""
from datetime import datetime, date, time, timedelta
import pytest

from services.horarios_livres_services import HorariosLivresService


def _setup(monkeypatch, jornadas, agendamentos, bloqueios, buffer_min=0):
    from dao.worktime_dao import HorariosTrabalhoDAO
    from dao.scheduling_dao import AgendamentoDAO
    from dao.blocked_dao import BloqueioDAO
    from dao.professional_dao import ProfissionalDAO

    monkeypatch.setattr(HorariosTrabalhoDAO, 'buscar_por_profissional_e_dia',
                        staticmethod(lambda pid, dow: jornadas))
    monkeypatch.setattr(AgendamentoDAO, 'buscar_do_dia',
                        staticmethod(lambda pid, d: agendamentos))
    monkeypatch.setattr(BloqueioDAO, 'listar_todos_bloqueios_do_dia',
                        staticmethod(lambda pid, d: bloqueios))
    monkeypatch.setattr(ProfissionalDAO, 'buscar_por_id',
                        staticmethod(lambda pid, filial_id=None: {'id': pid, 'intervalo_minutos': buffer_min}))


def test_a3_buffer_aplicado_a_bloqueio_horario(monkeypatch):
    """Bloqueio 14:00-15:00, buffer 15min → 13:45-15:15 é zona de conflito."""
    dia = date(2024, 5, 10)
    jornadas = [{'hora_inicio': time(8, 0), 'hora_fim': time(18, 0)}]
    bloqueios = [{'inicio': datetime(2024, 5, 10, 14, 0),
                  'fim': datetime(2024, 5, 10, 15, 0), 'tipo': 'horario', 'motivo': None}]
    _setup(monkeypatch, jornadas, [], bloqueios, buffer_min=15)

    # Antes do buffer: 13:30-13:44 (termina antes de 13:45) → livre
    assert HorariosLivresService.verificar_disponibilidade(
        1, datetime(2024, 5, 10, 13, 30), 14) is True
    # Invade o buffer (termina 13:46 > 13:45) → conflito
    assert HorariosLivresService.verificar_disponibilidade(
        1, datetime(2024, 5, 10, 13, 30), 16) is False
    # Dentro do bloqueio → conflito
    assert HorariosLivresService.verificar_disponibilidade(
        1, datetime(2024, 5, 10, 14, 30), 15) is False
    # Depois do buffer: 15:15 em diante → livre
    assert HorariosLivresService.verificar_disponibilidade(
        1, datetime(2024, 5, 10, 15, 15), 30) is True
    # Invade o buffer de baixo (começa 15:00) → conflito
    assert HorariosLivresService.verificar_disponibilidade(
        1, datetime(2024, 5, 10, 15, 0), 30) is False


def test_a3_bloqueio_dia_inteiro_sem_buffer(monkeypatch):
    """Bloqueio de dia inteiro NÃO aplica buffer — agendamento no início do dia seguinte é livre."""
    dia = date(2024, 5, 11)
    jornadas = [{'hora_inicio': time(0, 0), 'hora_fim': time(2, 0)}]
    # Bloqueio "dia 10" — 00:00 até 23:59:59.999999
    bloqueios = [{'inicio': datetime(2024, 5, 10, 0, 0),
                  'fim': datetime(2024, 5, 10, 23, 59, 59, 999999),
                  'tipo': 'dia', 'motivo': 'feriado'}]
    _setup(monkeypatch, jornadas, [], bloqueios, buffer_min=60)

    # Se o dia bloqueado tivesse buffer, 00:00-01:00 do dia 11 seria conflito.
    # Como não aplica buffer, 00:00-01:00 é livre.
    assert HorariosLivresService.verificar_disponibilidade(
        1, datetime(2024, 5, 11, 0, 0), 60) is True


def test_a4_verificar_consistente_com_calcular(monkeypatch):
    """Qualquer janela que verificar_disponibilidade aceita deve estar em alguma fatia de calcular."""
    dia = date(2024, 5, 10)
    jornadas = [{'hora_inicio': time(8, 0), 'hora_fim': time(18, 0)}]
    agendamentos = [{'id': 1, 'data_hora': datetime(2024, 5, 10, 10, 0),
                     'duracao_minutos': 30}]
    bloqueios = [{'inicio': datetime(2024, 5, 10, 14, 0),
                  'fim': datetime(2024, 5, 10, 15, 0), 'tipo': 'horario', 'motivo': None}]
    _setup(monkeypatch, jornadas, agendamentos, bloqueios, buffer_min=15)

    fatias = HorariosLivresService.calcular_horarios_livres(1, dia, duracao_necessaria=None)

    # Amostra vários pontos; verificar_disponibilidade == "cabe em alguma fatia"
    for hora in [8, 9, 10, 11, 12, 13, 14, 15, 16, 17]:
        for minuto in [0, 15, 30, 45]:
            inicio = datetime(2024, 5, 10, hora, minuto)
            fim = inicio + timedelta(minutes=30)
            verif = HorariosLivresService.verificar_disponibilidade(1, inicio, 30)
            cabe = any(a <= inicio and fim <= b for a, b in fatias)
            assert verif == cabe, f"divergência em {inicio}: verif={verif} cabe={cabe}"


def test_ignorar_agendamento_id(monkeypatch):
    """ignorar_agendamento_id exclui o agendamento do cálculo (usado em remarcar)."""
    dia = date(2024, 5, 10)
    jornadas = [{'hora_inicio': time(8, 0), 'hora_fim': time(18, 0)}]
    agendamentos = [{'id': 42, 'data_hora': datetime(2024, 5, 10, 10, 0),
                     'duracao_minutos': 60}]
    _setup(monkeypatch, jornadas, agendamentos, [], buffer_min=0)

    # Sem ignorar → 10:00-11:00 não disponível (é o próprio agendamento)
    assert HorariosLivresService.verificar_disponibilidade(
        1, datetime(2024, 5, 10, 10, 0), 60) is False
    # Ignorando 42 → 10:00-11:00 fica livre (remarcar para o mesmo horário funciona)
    assert HorariosLivresService.verificar_disponibilidade(
        1, datetime(2024, 5, 10, 10, 0), 60, ignorar_agendamento_id=42) is True