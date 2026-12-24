from database.connection import get_connection


class ServicoDAO:

    @staticmethod
    def criar(nome, descricao, duracao_minutos, preco, ativo, filial_id=None):
        conn = get_connection()
        cursor = conn.cursor()
        query = """
            INSERT INTO servicos (nome, descricao, duracao_minutos, preco, ativo, filial_id)
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        cursor.execute(query, (nome, descricao, duracao_minutos, preco, ativo, filial_id))
        conn.commit()
        servico_id = cursor.lastrowid
        cursor.close()
        conn.close()
        return servico_id

    @staticmethod
    def listar(apenas_ativos=True, filial_id=None):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        query = "SELECT * FROM servicos WHERE 1=1"
        params = []
        if apenas_ativos:
            query += " AND ativo = 1"
        if filial_id is not None:
            query += " AND filial_id = %s"
            params.append(filial_id)
        cursor.execute(query, params)
        result = cursor.fetchall()
        cursor.close()
        conn.close()
        return result

    @staticmethod
    def buscar_por_id(servico_id, filial_id=None):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        if filial_id is not None:
            cursor.execute(
                "SELECT * FROM servicos WHERE id = %s AND filial_id = %s",
                (servico_id, filial_id),
            )
        else:
            cursor.execute(
                "SELECT * FROM servicos WHERE id = %s",
                (servico_id,),
            )
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        return result

    @staticmethod
    def atualizar(servico_id, dados, filial_id=None):
        conn = get_connection()
        cursor = conn.cursor()
        fields = []
        values = []
        for key in ['nome', 'descricao', 'duracao_minutos', 'preco', 'ativo']:
            if key in dados:
                fields.append(f"{key} = %s")
                values.append(dados[key])
        if not fields:
            return False
        values.append(servico_id)
        where = "id = %s"
        if filial_id is not None:
            where += " AND filial_id = %s"
            values.append(filial_id)
        query = f"UPDATE servicos SET {', '.join(fields)} WHERE {where}"
        cursor.execute(query, values)
        conn.commit()
        affected = cursor.rowcount
        cursor.close()
        conn.close()
        return affected > 0

    @staticmethod
    def deletar(servico_id, filial_id=None):
        conn = get_connection()
        cursor = conn.cursor()
        if filial_id is not None:
            cursor.execute(
                "DELETE FROM servicos WHERE id = %s AND filial_id = %s",
                (servico_id, filial_id),
            )
        else:
            cursor.execute("DELETE FROM servicos WHERE id = %s", (servico_id,))
        conn.commit()
        affected = cursor.rowcount
        cursor.close()
        conn.close()
        return affected > 0

    @staticmethod
    def contar_ativos(filial_id=None):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            if filial_id is not None:
                cursor.execute(
                    "SELECT COUNT(*) FROM servicos WHERE ativo = 1 AND filial_id = %s",
                    (filial_id,),
                )
            else:
                cursor.execute("SELECT COUNT(*) FROM servicos WHERE ativo = 1")
            result = cursor.fetchone()
            return result[0] if result else 0
        finally:
            cursor.close()
            conn.close()