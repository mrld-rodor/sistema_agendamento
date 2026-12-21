"""
Testes do motor de agendamento (HorariosLivresService).
Estratégia: DAOs mockados, nenhum teste toca o banco real.
"""
from datetime import datetime, time, date
from unittest.mock import patch

import pytest

from services.horarios_livres_services import HorariosLivresService


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------
def jornada(ini_h, ini_m, fim_h, fim_m):
    return [{'hora_inicio': time(ini_h, ini_m), 'hora_fim': time(fim_h, fim_m)}]


def prof(buffer=15):
    return {'id': 1, 'intervalo_minutos': buffer, 'ativo': True}


PATH = 'services.horarios_livres_services'


# ==================================================================
# A. verificar_disponibilidade
# ==================================================================

def test_a1_sem_jornada_rejeita():
    with patch(f'{PATH}.HorariosTrabalhoDAO.buscar_por_profissional_e_dia', return_value=[]):
        ok = HorariosLivresService.verificar_disponibilidade(
            1, datetime(2026, 3, 25, 19, 0), 30
        )
    assert ok is False


def test_a2_fora_da_jornada_rejeita():
    with patch(f'{PATH}.HorariosTrabalhoDAO.buscar_por_profissional_e_dia',
               return_value=jornada(18, 0, 23, 59)), \
         patch(f'{PATH}.ProfissionalDAO.buscar_por_id', return_value=prof()), \
         patch(f'{PATH}.AgendamentoDAO.buscar_do_dia', return_value=[]), \
         patch(f'{PATH}.BloqueioDAO.listar_todos_bloqueios_do_dia', return_value=[]):
        ok = HorariosLivresService.verificar_disponibilidade(
            1, datetime(2026, 3, 25, 10, 0), 30
        )
    assert ok is False


def test_a3_dentro_sem_conflito_aceita():
    with patch(f'{PATH}.HorariosTrabalhoDAO.buscar_por_profissional_e_dia',
               return_value=jornada(18, 0, 23, 59)), \
         patch(f'{PATH}.ProfissionalDAO.buscar_por_id', return_value=prof()), \
         patch(f'{PATH}.AgendamentoDAO.buscar_do_dia', return_value=[]), \
         patch(f'{PATH}.BloqueioDAO.listar_todos_bloqueios_do_dia', return_value=[]):
        ok = HorariosLivresService.verificar_disponibilidade(
            1, datetime(2026, 3, 25, 19, 0), 30
        )
    assert ok is True


def test_a4_conflito_agendamento_rejeita():
    """Agendamento existente 19:00-20:00 bloqueia a janela 19:00-19:30."""
    agendamento_conflitante = {
        'id': 1,
        'data_hora': datetime(2026, 3, 25, 19, 0),
        'duracao_minutos': 60,
    }
    with patch(f'{PATH}.HorariosTrabalhoDAO.buscar_por_profissional_e_dia',
               return_value=jornada(18, 0, 23, 59)), \
         patch(f'{PATH}.ProfissionalDAO.buscar_por_id', return_value=prof()), \
         patch(f'{PATH}.AgendamentoDAO.buscar_do_dia',
               return_value=[agendamento_conflitante]), \
         patch(f'{PATH}.BloqueioDAO.listar_todos_bloqueios_do_dia', return_value=[]):
        ok = HorariosLivresService.verificar_disponibilidade(
            1, datetime(2026, 3, 25, 19, 0), 30
        )
    assert ok is False


def test_a5_conflito_bloqueio_rejeita():
    """Bloqueio de horário 19:00-20:00 bloqueia a janela 19:00-19:30."""
    bloqueio_conflitante = {
        'inicio': datetime(2026, 3, 25, 19, 0),
        'fim': datetime(2026, 3, 25, 20, 0),
        'tipo': 'horario',
        'motivo': None,
    }
    with patch(f'{PATH}.HorariosTrabalhoDAO.buscar_por_profissional_e_dia',
               return_value=jornada(18, 0, 23, 59)), \
         patch(f'{PATH}.ProfissionalDAO.buscar_por_id', return_value=prof()), \
         patch(f'{PATH}.AgendamentoDAO.buscar_do_dia', return_value=[]), \
         patch(f'{PATH}.BloqueioDAO.listar_todos_bloqueios_do_dia',
               return_value=[bloqueio_conflitante]):
        ok = HorariosLivresService.verificar_disponibilidade(
            1, datetime(2026, 3, 25, 19, 0), 30
        )
    assert ok is False


def test_a6_jornada_cruza_meia_noite_aceita_22h():
    with patch(f'{PATH}.HorariosTrabalhoDAO.buscar_por_profissional_e_dia',
               return_value=jornada(18, 0, 0, 0)), \
         patch(f'{PATH}.ProfissionalDAO.buscar_por_id', return_value=prof()), \
         patch(f'{PATH}.AgendamentoDAO.buscar_do_dia', return_value=[]), \
         patch(f'{PATH}.BloqueioDAO.listar_todos_bloqueios_do_dia', return_value=[]):
        ok = HorariosLivresService.verificar_disponibilidade(
            1, datetime(2026, 3, 25, 22, 0), 30
        )
    assert ok is True


def test_a7_jornada_cruza_meia_noite_rejeita_transbordo():
    with patch(f'{PATH}.HorariosTrabalhoDAO.buscar_por_profissional_e_dia',
               return_value=jornada(18, 0, 0, 0)), \
         patch(f'{PATH}.ProfissionalDAO.buscar_por_id', return_value=prof()), \
         patch(f'{PATH}.AgendamentoDAO.buscar_do_dia', return_value=[]), \
         patch(f'{PATH}.BloqueioDAO.listar_todos_bloqueios_do_dia', return_value=[]):
        ok = HorariosLivresService.verificar_disponibilidade(
            1, datetime(2026, 3, 25, 23, 30), 60
        )
    assert ok is False


# ==================================================================
# B. calcular_horarios_livres
# ==================================================================

DATA = date(2026, 3, 25)


def _calcular(agendamentos=None, bloqueios=None, buffer=15, duracao=None,
              jornadas_lista=None):
    with patch(f'{PATH}.HorariosTrabalhoDAO.buscar_por_profissional_e_dia',
               return_value=jornadas_lista if jornadas_lista is not None
               else jornada(8, 0, 12, 0)), \
         patch(f'{PATH}.AgendamentoDAO.buscar_do_dia',
               return_value=agendamentos or []), \
         patch(f'{PATH}.BloqueioDAO.listar_todos_bloqueios_do_dia',
               return_value=bloqueios or []), \
         patch(f'{PATH}.ProfissionalDAO.buscar_por_id',
               return_value=prof(buffer=buffer)):
        return HorariosLivresService.calcular_horarios_livres(1, DATA, duracao)


def test_b1_sem_jornada_retorna_vazio():
    result = _calcular(jornadas_lista=[])
    assert result == []


def test_b2_sem_eventos_retorna_jornada_inteira():
    result = _calcular()
    esperado = [(datetime(2026, 3, 25, 8, 0), datetime(2026, 3, 25, 12, 0))]
    assert result == esperado


def test_b3_evento_no_meio_divide_jornada():
    agenda = [{
        'data_hora': datetime(2026, 3, 25, 10, 0),
        'duracao_minutos': 30,
    }]
    result = _calcular(agendamentos=agenda, buffer=0)
    esperado = [
        (datetime(2026, 3, 25, 8, 0),  datetime(2026, 3, 25, 10, 0)),
        (datetime(2026, 3, 25, 10, 30), datetime(2026, 3, 25, 12, 0)),
    ]
    assert result == esperado


def test_b4_buffer_simetrico():
    """Buffer aplicado dos dois lados do evento (antes e depois)."""
    agenda = [{
        'data_hora': datetime(2026, 3, 25, 10, 0),
        'duracao_minutos': 30,
    }]
    # jornada 8-12, evento 10:00-10:30, buffer 15 → efetivo 9:45-10:45
    result = _calcular(agendamentos=agenda, buffer=15)
    esperado = [
        (datetime(2026, 3, 25, 8, 0), datetime(2026, 3, 25, 9, 45)),
        (datetime(2026, 3, 25, 10, 45), datetime(2026, 3, 25, 12, 0)),
    ]
    assert result == esperado


def test_b5_evento_cobre_jornada_com_buffer_nao_gera_fatia_negativa():
    """Evento + buffer cobre jornada inteira → resultado vazio, sem fatia negativa."""
    agenda = [{
        'data_hora': datetime(2026, 3, 25, 8, 0),
        'duracao_minutos': 240,  # 8:00-12:00 (cobre jornada 8-12 exatamente)
    }]
    # efetivo 7:45-12:15 → cobre jornada inteira
    result = _calcular(agendamentos=agenda, buffer=15)
    assert result == []
    for i, f in result:
        assert f > i, f"Fatia inválida: ({i}, {f})"


def test_b6_evento_antes_da_jornada_com_buffer_invadindo():
    agenda = [{
        'data_hora': datetime(2026, 3, 25, 17, 0),
        'duracao_minutos': 50,
    }]
    result = _calcular(agendamentos=agenda, buffer=15,
                       jornadas_lista=jornada(18, 0, 20, 0))
    esperado = [(datetime(2026, 3, 25, 18, 5), datetime(2026, 3, 25, 20, 0))]
    assert result == esperado


def test_b7_filtro_por_duracao_rejeita_fatias_pequenas():
    agenda = [{
        'data_hora': datetime(2026, 3, 25, 10, 0),
        'duracao_minutos': 30,
    }]
    result = _calcular(agendamentos=agenda, buffer=15, duracao=120)
    assert result == []


def test_b8_filtro_por_duracao_aceita_fatias_suficientes():
    agenda = [{
        'data_hora': datetime(2026, 3, 25, 10, 0),
        'duracao_minutos': 30,
    }]
    result = _calcular(agendamentos=agenda, buffer=15, duracao=60)
    assert len(result) == 2


def test_b9_jornada_cruza_meia_noite():
    result = _calcular(buffer=0, jornadas_lista=jornada(22, 0, 2, 0))
    esperado = [(datetime(2026, 3, 25, 22, 0), datetime(2026, 3, 26, 2, 0))]
    assert result == esperado


def test_b10_nenhuma_fatia_negativa_por_construcao():
    agenda = [{
        'data_hora': datetime(2026, 3, 25, 9, 30),
        'duracao_minutos': 120,
    }]
    result = _calcular(agendamentos=agenda, buffer=60)
    for i, f in result:
        assert f > i, f"Fatia inválida: ({i}, {f})"