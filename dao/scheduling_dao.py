from database.connection import get_connection
from datetime import timedelta


class AgendamentoDAO:

    @staticmethod
    def criar(cliente_id, profissional_id, servico_id, data_hora, filial_id, conn=None):
        own = conn is None
        if own:
            conn = get_connection()
        cursor = conn.cursor()

        query = """
            INSERT INTO agendamentos
            (cliente_id, profissional_id, servico_id, data_hora, filial_id)
            VALUES (%s, %s, %s, %s, %s)
        """

        cursor.execute(
            query,
            (cliente_id, profissional_id, servico_id, data_hora, filial_id)
        )
        agendamento_id = cursor.lastrowid

        cursor.close()
        if own:
            conn.commit()
            conn.close()

        return agendamento_id
    

    @staticmethod
    def buscar_por_id(agendamento_id, filial_id=None):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        if filial_id is not None:
            query = """
                SELECT a.*, s.duracao_minutos, s.nome as servico_nome, c.nome as cliente_nome, p.nome as profissional_nome
                FROM agendamentos a
                JOIN servicos s ON s.id = a.servico_id
                JOIN clientes c ON c.id = a.cliente_id
                JOIN profissionais p ON p.id = a.profissional_id
                WHERE a.id = %s AND a.filial_id = %s
            """
            cursor.execute(query, (agendamento_id, filial_id))
        else:
            query = """
                SELECT a.*, s.duracao_minutos, s.nome as servico_nome, c.nome as cliente_nome, p.nome as profissional_nome
                FROM agendamentos a
                JOIN servicos s ON s.id = a.servico_id
                JOIN clientes c ON c.id = a.cliente_id
                JOIN profissionais p ON p.id = a.profissional_id
                WHERE a.id = %s
            """
            cursor.execute(query, (agendamento_id,))
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        return result


    @staticmethod
    def listar_por_profissional_e_data(profissional_id, data):
        from datetime import timedelta
        from utils.datetime_utils import parse_date

        data_obj = parse_date(data)
        data_fim = data_obj + timedelta(days=1)

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
            SELECT 
                a.id,
                a.data_hora,
                c.nome AS cliente,
                s.nome AS servico,
                s.duracao_minutos,
                s.preco
            FROM agendamentos a
            JOIN clientes c ON c.id = a.cliente_id
            JOIN servicos s ON s.id = a.servico_id
            WHERE a.profissional_id = %s
              AND a.data_hora >= %s AND a.data_hora < %s
            ORDER BY a.data_hora
        """

        cursor.execute(query, (profissional_id, data_obj, data_fim))
        resultados = cursor.fetchall()

        cursor.close()
        conn.close()

        return resultados


    @staticmethod
    def listar_semana(profissional_id, data_inicio):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
            SELECT 
                a.id,
                a.data_hora,
                c.nome AS cliente,
                s.nome AS servico,
                s.duracao_minutos
            FROM agendamentos a
            JOIN clientes c ON c.id = a.cliente_id
            JOIN servicos s ON s.id = a.servico_id
            WHERE a.profissional_id = %s
              AND a.data_hora BETWEEN %s AND DATE_ADD(%s, INTERVAL 7 DAY)
            ORDER BY a.data_hora
        """

        cursor.execute(query, (profissional_id, data_inicio, data_inicio))
        dados = cursor.fetchall()

        cursor.close()
        conn.close()

        return dados
    

    @staticmethod
    def buscar_do_dia(profissional_id, data):
        from datetime import timedelta
        from utils.datetime_utils import parse_date

        data_obj = parse_date(data)
        data_fim = data_obj + timedelta(days=1)

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT a.id, a.data_hora, s.duracao_minutos
            FROM agendamentos a
            JOIN servicos s ON s.id = a.servico_id
            WHERE a.profissional_id = %s
            AND a.data_hora >= %s AND a.data_hora < %s
            ORDER BY a.data_hora
        """, (profissional_id, data_obj, data_fim))
        dados = cursor.fetchall()
        cursor.close()
        conn.close()
        return dados


    @staticmethod
    def calendario_mensal(profissional_id, ano, mes):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
            SELECT 
                DATE(a.data_hora) AS dia,
                COUNT(*) AS total_agendamentos
            FROM agendamentos a
            WHERE a.profissional_id = %s
            AND YEAR(a.data_hora) = %s
            AND MONTH(a.data_hora) = %s
            GROUP BY DATE(a.data_hora)
            ORDER BY dia
        """

        cursor.execute(query, (profissional_id, ano, mes))
        dados = cursor.fetchall()

        cursor.close()
        conn.close()

        return dados
    

    @staticmethod
    def calendario_completo(profissional_id, ano, mes):
        
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
            SELECT 
                d.dia,
                COALESCE(a.total, 0) AS total_agendamentos,
                CASE
                    WHEN b.data IS NOT NULL THEN 'bloqueado'
                    WHEN a.total IS NOT NULL THEN 'ocupado'
                    ELSE 'livre'
                END AS status
            FROM (
                SELECT DATE(CONCAT(%s,'-',%s,'-01')) + INTERVAL seq DAY AS dia
                FROM (
                    SELECT 0 seq UNION SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION
                    SELECT 4 UNION SELECT 5 UNION SELECT 6 UNION SELECT 7 UNION
                    SELECT 8 UNION SELECT 9 UNION SELECT 10 UNION SELECT 11 UNION
                    SELECT 12 UNION SELECT 13 UNION SELECT 14 UNION SELECT 15 UNION
                    SELECT 16 UNION SELECT 17 UNION SELECT 18 UNION SELECT 19 UNION
                    SELECT 20 UNION SELECT 21 UNION SELECT 22 UNION SELECT 23 UNION
                    SELECT 24 UNION SELECT 25 UNION SELECT 26 UNION SELECT 27 UNION
                    SELECT 28 UNION SELECT 29 UNION SELECT 30 UNION SELECT 31
                ) seqs
            ) d
            LEFT JOIN (
                SELECT DATE(data_hora) dia, COUNT(*) total
                FROM agendamentos
                WHERE profissional_id = %s
                GROUP BY DATE(data_hora)
            ) a ON a.dia = d.dia
            LEFT JOIN dias_bloqueados b
              ON b.data = d.dia AND b.profissional_id = %s
            WHERE MONTH(d.dia) = %s
        """

        cursor.execute(
            query,
            (ano, mes, profissional_id, profissional_id, mes)
        )

        dados = cursor.fetchall()

        cursor.close()
        conn.close()

        return dados    


    @staticmethod
    def listar(data=None, profissional_id=None, cliente_id=None, filial_id=None):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
            SELECT 
                a.id,
                a.data_hora,
                c.nome AS cliente,
                p.nome AS profissional,
                s.nome AS servico,
                s.duracao_minutos
            FROM agendamentos a
            JOIN clientes c ON c.id = a.cliente_id
            JOIN profissionais p ON p.id = a.profissional_id
            JOIN servicos s ON s.id = a.servico_id
            WHERE 1=1
        """

        params = []
        if data:
            from datetime import timedelta
            from utils.datetime_utils import parse_date
            data_obj = parse_date(data)
            data_fim = data_obj + timedelta(days=1)
            query += " AND a.data_hora >= %s AND a.data_hora < %s"
            params.extend([data_obj, data_fim])
        if profissional_id:
            query += " AND a.profissional_id = %s"
            params.append(profissional_id)
        if cliente_id:
            query += " AND a.cliente_id = %s"
            params.append(cliente_id)
        if filial_id is not None:
            query += " AND a.filial_id = %s"
            params.append(filial_id)
        query += " ORDER BY a.data_hora"
        cursor.execute(query, params)
        resultados = cursor.fetchall()
        cursor.close()
        conn.close()
        return resultados


    @staticmethod
    def remarcar(agendamento_id, nova_data_hora, conn=None):
        """
        Atualiza a data/hora de um agendamento. Não faz validações.
        Retorna True se atualizou, False caso contrário.
        """
        own = conn is None
        if own:
            conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE agendamentos SET data_hora = %s WHERE id = %s",
            (nova_data_hora, agendamento_id)
        )
        afetados = cursor.rowcount
        cursor.close()
        if own:
            conn.commit()
            conn.close()
        return afetados > 0
    

    @staticmethod
    def deletar(agendamento_id):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "DELETE FROM agendamentos WHERE id = %s",
            (agendamento_id,)
        )

        afetados = cursor.rowcount

        conn.commit()
        cursor.close()
        conn.close()

        return afetados > 0
    

    @staticmethod
    def verificar_conflito(profissional_id, inicio_intervalo, fim_intervalo, ignorar_agendamento_id=None, buffer_minutos=0):
        """
        Verifica se há conflito com outros agendamentos considerando buffer.
        Retorna True se houver conflito, False caso contrário.
        """
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        
        query = """
            SELECT COUNT(*) as total
            FROM agendamentos a
            JOIN servicos s ON a.servico_id = s.id
            WHERE a.profissional_id = %s
            AND a.data_hora < DATE_ADD(%s, INTERVAL %s MINUTE)
            AND DATE_ADD(a.data_hora, INTERVAL s.duracao_minutos + %s MINUTE) > %s
        """
        params = [profissional_id, fim_intervalo, buffer_minutos, buffer_minutos, inicio_intervalo]        
        if ignorar_agendamento_id:
            query += " AND a.id != %s"
            params.append(ignorar_agendamento_id)
        
        cursor.execute(query, params)
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        
        return result['total'] > 0
    
    @staticmethod
    def contar_hoje(profissional_id=None, filial_id=None):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            query = ("SELECT COUNT(*) FROM agendamentos "
                     "WHERE data_hora >= CURDATE() "
                     "AND data_hora < CURDATE() + INTERVAL 1 DAY")
            params = []
            if profissional_id:
                query += " AND profissional_id = %s"
                params.append(profissional_id)
            if filial_id is not None:
                query += " AND filial_id = %s"
                params.append(filial_id)
            cursor.execute(query, params)
            result = cursor.fetchone()
            return result[0] if result else 0
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def contar_mes(profissional_id=None, filial_id=None):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            base_query = """
                SELECT COUNT(*) FROM agendamentos 
                WHERE data_hora >= DATE_FORMAT(CURDATE(), '%Y-%m-01')
                AND data_hora < DATE_FORMAT(CURDATE() + INTERVAL 1 MONTH, '%Y-%m-01')
            """
            params = []
            if profissional_id is not None:
                base_query += " AND profissional_id = %s"
                params.append(profissional_id)
            if filial_id is not None:
                base_query += " AND filial_id = %s"
                params.append(filial_id)
            cursor.execute(base_query, params)
            result = cursor.fetchone()
            return result[0] if result else 0
        finally:
            cursor.close()
            conn.close()