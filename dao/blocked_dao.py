import logging
logger = logging.getLogger(__name__)
from database.connection import get_connection
from datetime import time, timedelta, datetime, date
from utils.datetime_utils import parse_date


def formatar_timedelta(td):
    if td is None:
        return None
    total_segundos = int(td.total_seconds())
    horas = total_segundos // 3600
    minutos = (total_segundos % 3600) // 60
    segundos = total_segundos % 60
    return f"{horas:02d}:{minutos:02d}:{segundos:02d}"


class BloqueioDAO:

    # ---------- Bloqueios de dia inteiro ----------
    @staticmethod
    def bloquear_dia(profissional_id, data, motivo=None, conn=None):
        """A8: idempotente. Aceita conn (transação externa) ou abre própria."""
        data = parse_date(data)
        own = conn is None
        if own:
            conn = get_connection()
        try:
            cur = conn.cursor(dictionary=True)
            cur.execute("""
                SELECT id FROM dias_bloqueados
                WHERE profissional_id = %s AND data = %s
            """, (profissional_id, data))
            existente = cur.fetchone()
            cur.close()
            if existente:
                if own:
                    conn.close()
                return existente['id']

            cur = conn.cursor()
            cur.execute("""
                INSERT INTO dias_bloqueados (profissional_id, data, motivo)
                VALUES (%s, %s, %s)
            """, (profissional_id, data, motivo))
            novo_id = cur.lastrowid
            cur.close()
            if own:
                conn.commit()
                conn.close()
            return novo_id
        except Exception:
            if own:
                try:
                    conn.rollback()
                except Exception:
                    pass
                conn.close()
            raise


    @staticmethod
    def dias_bloqueados(profissional_id, data=None):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        query = "SELECT id, data, motivo FROM dias_bloqueados WHERE profissional_id = %s"
        params = [profissional_id]
        if data:
            query += " AND data = %s"
            params.append(data)
        cursor.execute(query, params)
        registros = cursor.fetchall()
        cursor.close()
        conn.close()
        for r in registros:
            if isinstance(r['data'], (date, datetime)):
                r['data'] = r['data'].isoformat()
        return registros


    # ---------- Bloqueios de horário específico ----------
    @staticmethod
    def bloquear_horario(profissional_id, data, inicio, fim, motivo=None, conn=None):
        own = conn is None
        if own:
            conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO horarios_bloqueados
            (profissional_id, data, hora_inicio, hora_fim, motivo)
            VALUES (%s, %s, %s, %s, %s)
        """, (profissional_id, data, inicio, fim, motivo))
        cursor.close()
        if own:
            conn.commit()
            conn.close()


    @staticmethod
    def horarios_bloqueados_do_dia(profissional_id, data=None):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        query = """
            SELECT id, data, hora_inicio, hora_fim, motivo
            FROM horarios_bloqueados
            WHERE profissional_id = %s
        """
        params = [profissional_id]
        if data:
            query += " AND data = %s"
            params.append(data)
        cursor.execute(query, params)
        registros = cursor.fetchall()
        cursor.close()
        conn.close()
        bloqueios = []
        for r in registros:
            item = {
                'id': r['id'],
                'data': r['data'].isoformat() if isinstance(r['data'], (date, datetime)) else r['data'],
                'hora_inicio': formatar_timedelta(r['hora_inicio']),
                'hora_fim': formatar_timedelta(r['hora_fim']),
                'motivo': r['motivo']
            }
            bloqueios.append(item)
        return bloqueios


    # ---------- Bloqueios de período ----------
    @staticmethod
    def bloquear_periodo(profissional_id, data_inicio, data_fim, motivo=None, conn=None):
        inicio = parse_date(data_inicio)
        fim = parse_date(data_fim)
        own = conn is None
        if own:
            conn = get_connection()
        cursor = conn.cursor()
        dia_atual = inicio
        while dia_atual <= fim:
            cursor.execute("""
                INSERT IGNORE INTO dias_bloqueados
                (profissional_id, data, motivo)
                VALUES (%s, %s, %s)
            """, (profissional_id, dia_atual, motivo))
            dia_atual += timedelta(days=1)
        cursor.close()
        if own:
            conn.commit()
            conn.close()


    # ---------- Bloqueios recorrentes ----------
    @staticmethod
    def criar_bloqueio_recorrente(profissional_id, dia_semana, hora_inicio, hora_fim,
                                  data_inicio=None, data_fim=None, motivo=None, conn=None):
        own = conn is None
        if own:
            conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO bloqueios_recorrentes
            (profissional_id, dia_semana, hora_inicio, hora_fim, data_inicio, data_fim, motivo)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (profissional_id, dia_semana, hora_inicio, hora_fim, data_inicio, data_fim, motivo))
        novo_id = cursor.lastrowid
        cursor.close()
        if own:
            conn.commit()
            conn.close()
        return novo_id


    @staticmethod
    def listar_bloqueios_recorrentes(profissional_id=None, data_referencia=None):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        query = "SELECT * FROM bloqueios_recorrentes WHERE 1=1"
        params = []
        if profissional_id:
            query += " AND profissional_id = %s"
            params.append(profissional_id)
        if data_referencia:
            if isinstance(data_referencia, str):
                data_referencia = datetime.strptime(data_referencia, "%Y-%m-%d").date()
            query += """ AND (data_inicio IS NULL OR data_inicio <= %s)
                         AND (data_fim IS NULL OR data_fim >= %s)
                         AND dia_semana = %s """
            params.extend([data_referencia, data_referencia, data_referencia.weekday()])
        cursor.execute(query, params)
        resultados = cursor.fetchall()
        cursor.close()
        conn.close()
        for r in resultados:
            if isinstance(r['hora_inicio'], timedelta):
                r['hora_inicio'] = formatar_timedelta(r['hora_inicio'])
            if isinstance(r['hora_fim'], timedelta):
                r['hora_fim'] = formatar_timedelta(r['hora_fim'])
            if isinstance(r['data_inicio'], (date, datetime)):
                r['data_inicio'] = r['data_inicio'].isoformat() if r['data_inicio'] else None
            if isinstance(r['data_fim'], (date, datetime)):
                r['data_fim'] = r['data_fim'].isoformat() if r['data_fim'] else None
        return resultados


    @staticmethod
    def apagar_bloqueio_recorrente(bloqueio_id):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM bloqueios_recorrentes WHERE id = %s", (bloqueio_id,))
        afetados = cursor.rowcount
        conn.commit()
        cursor.close()
        conn.close()
        return afetados > 0


    # ---------- Unificação de bloqueios do dia ----------
    @staticmethod
    def listar_todos_bloqueios_do_dia(profissional_id, data):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        bloqueios = []

        cursor.execute("""
            SELECT data, motivo FROM dias_bloqueados
            WHERE profissional_id = %s AND data = %s
        """, (profissional_id, data))
        dias = cursor.fetchall()
        for d in dias:
            inicio = datetime.combine(d['data'], datetime.min.time())
            fim = datetime.combine(d['data'], datetime.max.time())
            bloqueios.append({
                'inicio': inicio, 'fim': fim,
                'motivo': d['motivo'], 'tipo': 'dia'
            })

        cursor.execute("""
            SELECT data, hora_inicio, hora_fim, motivo FROM horarios_bloqueados
            WHERE profissional_id = %s AND data = %s
        """, (profissional_id, data))
        horarios = cursor.fetchall()
        for h in horarios:
            inicio = datetime.combine(h['data'], h['hora_inicio'])
            fim = datetime.combine(h['data'], h['hora_fim'])
            bloqueios.append({
                'inicio': inicio, 'fim': fim,
                'motivo': h['motivo'], 'tipo': 'horario'
            })

        dia_semana = data.weekday()
        cursor.execute("""
            SELECT hora_inicio, hora_fim, motivo FROM bloqueios_recorrentes
            WHERE profissional_id = %s
            AND dia_semana = %s
            AND (data_inicio IS NULL OR data_inicio <= %s)
            AND (data_fim IS NULL OR data_fim >= %s)
        """, (profissional_id, dia_semana, data, data))
        recorrentes = cursor.fetchall()

        def timedelta_to_time(td):
            if isinstance(td, timedelta):
                total_seconds = int(td.total_seconds())
                hours = total_seconds // 3600
                minutes = (total_seconds % 3600) // 60
                seconds = total_seconds % 60
                return time(hours, minutes, seconds)
            return td

        for r in recorrentes:
            hora_inicio = timedelta_to_time(r['hora_inicio'])
            hora_fim = timedelta_to_time(r['hora_fim'])
            inicio = datetime.combine(data, hora_inicio)
            fim = datetime.combine(data, hora_fim)
            bloqueios.append({
                'inicio': inicio, 'fim': fim,
                'motivo': r['motivo'], 'tipo': 'recorrente'
            })

        cursor.close()
        conn.close()
        return bloqueios


    # ---------- Listagem geral ----------
    @staticmethod
    def listar_todos_bloqueios(profissional_id, data=None):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
            SELECT id, profissional_id, data,
                   NULL AS hora_inicio, NULL AS hora_fim,
                   motivo, 'dia' AS tipo
            FROM dias_bloqueados
            WHERE profissional_id = %s
        """
        params = [profissional_id]
        if data:
            query += " AND data = %s"
            params.append(data)

        query += """
            UNION ALL
            SELECT id, profissional_id, data,
                   hora_inicio, hora_fim,
                   motivo, 'horario' AS tipo
            FROM horarios_bloqueados
            WHERE profissional_id = %s
        """
        params.append(profissional_id)
        if data:
            query += " AND data = %s"
            params.append(data)
        query += " ORDER BY data, hora_inicio"

        cursor.execute(query, params)
        dados = cursor.fetchall()

        for item in dados:
            if isinstance(item["hora_inicio"], timedelta):
                item["hora_inicio"] = formatar_timedelta(item["hora_inicio"])
            if isinstance(item["hora_fim"], timedelta):
                item["hora_fim"] = formatar_timedelta(item["hora_fim"])
            if isinstance(item["data"], (date, datetime)):
                item["data"] = item["data"].isoformat()

        cursor.close()
        conn.close()
        return dados


    # ---------- Buscas por ID ----------
    @staticmethod
    def buscar_bloqueio_dia_por_id(bloqueio_id):
        try:
            conn = get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM dias_bloqueados WHERE id = %s", (bloqueio_id,))
            result = cursor.fetchone()
            cursor.close()
            conn.close()
            return result
        except Exception as e:
            logger.error(f"Erro ao buscar bloqueio de dia {bloqueio_id}: {str(e)}")
            raise

    @staticmethod
    def buscar_bloqueio_horario_por_id(bloqueio_id):
        try:
            conn = get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM horarios_bloqueados WHERE id = %s", (bloqueio_id,))
            result = cursor.fetchone()
            cursor.close()
            conn.close()
            return result
        except Exception as e:
            logger.error(f"Erro ao buscar bloqueio de horário {bloqueio_id}: {str(e)}")
            raise

    @staticmethod
    def buscar_bloqueio_recorrente_por_id(bloqueio_id):
        try:
            conn = get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM bloqueios_recorrentes WHERE id = %s", (bloqueio_id,))
            result = cursor.fetchone()
            cursor.close()
            conn.close()
            return result
        except Exception as e:
            logger.error(f"Erro ao buscar bloqueio recorrente {bloqueio_id}: {str(e)}")
            raise


    # ---------- Deleções ----------
    @staticmethod
    def apagar_bloqueios_dia(bloqueio_id):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM dias_bloqueados WHERE id = %s", (bloqueio_id,))
        afetados = cursor.rowcount
        conn.commit()
        cursor.close()
        conn.close()
        return afetados > 0


    @staticmethod
    def apagar_bloqueios_horario(bloqueio_id):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM horarios_bloqueados WHERE id = %s", (bloqueio_id,))
        afetados = cursor.rowcount
        conn.commit()
        cursor.close()
        conn.close()
        return afetados > 0


    @staticmethod
    def verificar_conflito_bloqueios(profissional_id, inicio_intervalo, fim_intervalo):
        """Compat — não é mais chamado por verificar_disponibilidade."""
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        data_intervalo = inicio_intervalo.date()

        cursor.execute("""
            SELECT id FROM dias_bloqueados
            WHERE profissional_id = %s AND data = %s
        """, (profissional_id, data_intervalo))
        if cursor.fetchone():
            cursor.close()
            conn.close()
            return True

        cursor.execute("""
            SELECT id FROM horarios_bloqueados
            WHERE profissional_id = %s
            AND data = %s
            AND hora_inicio < %s
            AND hora_fim > %s
        """, (profissional_id, data_intervalo, fim_intervalo.time(), inicio_intervalo.time()))
        if cursor.fetchone():
            cursor.close()
            conn.close()
            return True

        dia_semana = data_intervalo.weekday()
        cursor.execute("""
            SELECT id FROM bloqueios_recorrentes
            WHERE profissional_id = %s
            AND dia_semana = %s
            AND (data_inicio IS NULL OR data_inicio <= %s)
            AND (data_fim IS NULL OR data_fim >= %s)
            AND hora_inicio < %s
            AND hora_fim > %s
        """, (
            profissional_id, dia_semana,
            data_intervalo, data_intervalo,
            fim_intervalo.time(), inicio_intervalo.time()
        ))
        if cursor.fetchone():
            cursor.close()
            conn.close()
            return True

        cursor.close()
        conn.close()
        return False


    @staticmethod
    def atualizar_dia(bloqueio_id, data, motivo=None):
        """Atualiza data e motivo de um bloqueio de dia inteiro."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE dias_bloqueados
            SET data = %s, motivo = %s
            WHERE id = %s
        """, (data, motivo, bloqueio_id))
        conn.commit()
        cursor.close()
        conn.close()


    @staticmethod
    def atualizar_horario(bloqueio_id, data, hora_inicio, hora_fim, motivo=None):
        """Atualiza data, horário e motivo de um bloqueio de horário."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE horarios_bloqueados
            SET data = %s, hora_inicio = %s, hora_fim = %s, motivo = %s
            WHERE id = %s
        """, (data, hora_inicio, hora_fim, motivo, bloqueio_id))
        conn.commit()
        cursor.close()
        conn.close()


    @staticmethod
    def atualizar_recorrente(bloqueio_id, dia_semana, hora_inicio, hora_fim,
                             data_inicio=None, data_fim=None, motivo=None):
        """Atualiza um bloqueio recorrente."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE bloqueios_recorrentes
            SET dia_semana = %s, hora_inicio = %s, hora_fim = %s,
                data_inicio = %s, data_fim = %s, motivo = %s
            WHERE id = %s
        """, (dia_semana, hora_inicio, hora_fim,
              data_inicio, data_fim, motivo, bloqueio_id))
        conn.commit()
        cursor.close()
        conn.close()