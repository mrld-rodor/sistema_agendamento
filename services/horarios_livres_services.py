"""
Serviço de horários livres.

Fonte única de verdade: `calcular_horarios_livres`.
`verificar_disponibilidade` é uma casca fina que delega para ela — garante
que UI e backend usem exatamente a mesma lógica (elimina A3 + A4 do relatório).

Regra de buffer (intervalo_minutos do profissional):
  - Agendamentos existentes: sim, simétrico (início - buffer, fim + buffer)
  - Bloqueios de horário: sim, simétrico
  - Bloqueios recorrentes: sim, simétrico
  - Bloqueios de dia inteiro: NÃO (já cobrem 00:00-23:59:59)
"""
from datetime import datetime, timedelta
from dao.scheduling_dao import AgendamentoDAO
from dao.blocked_dao import BloqueioDAO
from dao.worktime_dao import HorariosTrabalhoDAO
from dao.professional_dao import ProfissionalDAO


class HorariosLivresService:

    @staticmethod
    def verificar_disponibilidade(
        profissional_id,
        data_hora_inicio,
        duracao_minutos,
        ignorar_agendamento_id=None,
    ):
        """
        Retorna True se o intervalo [data_hora_inicio, data_hora_inicio+duracao]
        cabe em alguma fatia livre do profissional.

        Delega para calcular_horarios_livres — fonte única de verdade.
        Cobre jornada, agendamentos existentes (respeitando ignorar_agendamento_id),
        bloqueios de horário/recorrente (com buffer) e bloqueios de dia inteiro
        (sem buffer).
        """
        data_hora_fim = data_hora_inicio + timedelta(minutes=duracao_minutos)
        data = data_hora_inicio.date()

        intervalos = HorariosLivresService.calcular_horarios_livres(
            profissional_id=profissional_id,
            data=data,
            duracao_necessaria=None,
            ignorar_agendamento_id=ignorar_agendamento_id,
        )

        for inicio, fim in intervalos:
            if inicio <= data_hora_inicio and data_hora_fim <= fim:
                return True
        return False

    @staticmethod
    def calcular_horarios_livres(
        profissional_id,
        data,
        duracao_necessaria=None,
        ignorar_agendamento_id=None,
    ):
        """
        Retorna lista de tuplas (inicio, fim) com intervalos livres para o
        profissional na data.

        Buffer (intervalo_minutos do profissional) aplicado a:
          - agendamentos existentes: sim, simétrico
          - bloqueios de horário e recorrentes: sim, simétrico
          - bloqueios de dia inteiro: NÃO (já cobrem 00:00-23:59:59)

        ignorar_agendamento_id: exclui um agendamento específico do cálculo
        (usado em remarcar_agendamento para não conflitar consigo mesmo).
        """
        dia_semana = data.weekday()
        jornadas = HorariosTrabalhoDAO.buscar_por_profissional_e_dia(profissional_id, dia_semana)
        if not jornadas:
            return []

        agendamentos = AgendamentoDAO.buscar_do_dia(profissional_id, data)
        bloqueios = BloqueioDAO.listar_todos_bloqueios_do_dia(profissional_id, data)

        eventos = []
        for a in agendamentos:
            if ignorar_agendamento_id is not None and a['id'] == ignorar_agendamento_id:
                continue
            inicio = a['data_hora']
            fim = inicio + timedelta(minutes=a['duracao_minutos'])
            eventos.append({'inicio': inicio, 'fim': fim, 'tipo': 'agendamento'})
        for b in bloqueios:
            eventos.append({'inicio': b['inicio'], 'fim': b['fim'], 'tipo': b['tipo']})
        eventos.sort(key=lambda e: e['inicio'])

        profissional = ProfissionalDAO.buscar_por_id(profissional_id)
        intervalo_buffer = profissional.get('intervalo_minutos', 0) if profissional else 0
        buffer_td = timedelta(minutes=intervalo_buffer)

        intervalos_livres = []

        for j in jornadas:
            if isinstance(j['hora_inicio'], str):
                hora_inicio = datetime.strptime(j['hora_inicio'], '%H:%M').time()
            else:
                hora_inicio = j['hora_inicio']
            if isinstance(j['hora_fim'], str):
                hora_fim = datetime.strptime(j['hora_fim'], '%H:%M').time()
            else:
                hora_fim = j['hora_fim']

            inicio_jornada = datetime.combine(data, hora_inicio)
            fim_jornada = datetime.combine(data, hora_fim)
            if fim_jornada <= inicio_jornada:
                fim_jornada += timedelta(days=1)

            fatias = [(inicio_jornada, fim_jornada)]

            for evento in eventos:
                if evento['tipo'] == 'dia':
                    ev_start = evento['inicio']
                    ev_end = evento['fim']
                else:
                    ev_start = evento['inicio'] - buffer_td
                    ev_end = evento['fim'] + buffer_td

                novas_fatias = []
                for fatia_inicio, fatia_fim in fatias:
                    if ev_end <= fatia_inicio or ev_start >= fatia_fim:
                        novas_fatias.append((fatia_inicio, fatia_fim))
                        continue
                    if fatia_inicio < ev_start:
                        novas_fatias.append((fatia_inicio, ev_start))
                    if fatia_fim > ev_end:
                        novas_fatias.append((ev_end, fatia_fim))
                fatias = novas_fatias

            intervalos_livres.extend(fatias)

        if duracao_necessaria:
            return [
                (i, f) for i, f in intervalos_livres
                if (f - i).total_seconds() / 60 >= duracao_necessaria
            ]
        return intervalos_livres