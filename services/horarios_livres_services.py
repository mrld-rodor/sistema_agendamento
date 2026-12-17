from datetime import datetime, timedelta, time
from dao.scheduling_dao import AgendamentoDAO
from dao.blocked_dao import BloqueioDAO
from dao.worktime_dao import HorariosTrabalhoDAO
from dao.professional_dao import ProfissionalDAO


class HorariosLivresService:

    @staticmethod
    def verificar_disponibilidade(profissional_id, data_hora_inicio, duracao_minutos, ignorar_agendamento_id=None):
        data_hora_fim = data_hora_inicio + timedelta(minutes=duracao_minutos)

        # ---------- 1. Verificar jornada de trabalho ----------
        dia_semana = data_hora_inicio.weekday()
        jornadas = HorariosTrabalhoDAO.buscar_por_profissional_e_dia(profissional_id, dia_semana)

        if not jornadas:
            return False

        dentro_da_jornada = False
        for j in jornadas:
            if isinstance(j['hora_inicio'], str):
                hora_inicio = datetime.strptime(j['hora_inicio'], '%H:%M').time()
            else:
                hora_inicio = j['hora_inicio']

            if isinstance(j['hora_fim'], str):
                hora_fim = datetime.strptime(j['hora_fim'], '%H:%M').time()
            else:
                hora_fim = j['hora_fim']

            inicio_jornada = datetime.combine(data_hora_inicio.date(), hora_inicio)
            fim_jornada = datetime.combine(data_hora_inicio.date(), hora_fim)

            if fim_jornada <= inicio_jornada:
                fim_jornada += timedelta(days=1)

            if data_hora_inicio >= inicio_jornada and data_hora_fim <= fim_jornada:
                dentro_da_jornada = True
                break

        if not dentro_da_jornada:
            return False

        # ---------- 2. Verificar conflito com agendamentos ----------
        profissional = ProfissionalDAO.buscar_por_id(profissional_id)
        buffer = profissional.get('intervalo_minutos', 0) if profissional else 0

        conflito_agendamentos = AgendamentoDAO.verificar_conflito(
            profissional_id,
            data_hora_inicio,
            data_hora_fim,
            ignorar_agendamento_id,
            buffer
        )
        if conflito_agendamentos:
            return False

        # ---------- 3. Verificar conflito com bloqueios ----------
        conflito_bloqueios = BloqueioDAO.verificar_conflito_bloqueios(
            profissional_id,
            data_hora_inicio,
            data_hora_fim
        )
        if conflito_bloqueios:
            return False

        return True

    @staticmethod
    def calcular_horarios_livres(profissional_id, data, duracao_necessaria=None):
        """
        Retorna lista de tuplas (inicio, fim) com os intervalos livres
        para o profissional na data. Buffer aplicado simetricamente.
        """
        dia_semana = data.weekday()
        jornadas = HorariosTrabalhoDAO.buscar_por_profissional_e_dia(profissional_id, dia_semana)
        if not jornadas:
            return []

        agendamentos = AgendamentoDAO.buscar_do_dia(profissional_id, data)
        bloqueios = BloqueioDAO.listar_todos_bloqueios_do_dia(profissional_id, data)

        eventos = []
        for a in agendamentos:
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