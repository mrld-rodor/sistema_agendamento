from database.connection import get_connection


class ClienteDAO:

    @staticmethod
    def criar(nome, email, telefone, filial_id, conn=None):
        own = conn is None
        if own:
            conn = get_connection()
        cursor = conn.cursor()

        query = """
            INSERT INTO clientes (nome, email, telefone, filial_id)
            VALUES (%s, %s, %s, %s)
        """

        cursor.execute(query, (nome, email, telefone, filial_id))
        cliente_id = cursor.lastrowid

        cursor.close()
        if own:
            conn.commit()
            conn.close()

        return cliente_id

    @staticmethod
    def listar(filial_id):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, nome, email, telefone FROM clientes WHERE filial_id = %s",
            (filial_id,),
        )
        clientes = cursor.fetchall()
        cursor.close()
        conn.close()
        return clientes

    @staticmethod
    def buscar_por_id(cliente_id, filial_id):
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT * FROM clientes WHERE id = %s AND filial_id = %s",
            (cliente_id, filial_id),
        )
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        return result

    @staticmethod
    def atualizar(cliente_id, dados, filial_id):
        conn = get_connection()
        cursor = conn.cursor()
        fields = []
        values = []
        for key in ['nome', 'email', 'telefone']:
            if key in dados:
                fields.append(f"{key} = %s")
                values.append(dados[key])
        if not fields:
            return False
        values.extend([cliente_id, filial_id])
        query = f"UPDATE clientes SET {', '.join(fields)} WHERE id = %s AND filial_id = %s"
        cursor.execute(query, values)
        conn.commit()
        affected = cursor.rowcount
        cursor.close()
        conn.close()
        return affected > 0

    @staticmethod
    def deletar(cliente_id, filial_id):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM clientes WHERE id = %s AND filial_id = %s",
            (cliente_id, filial_id),
        )
        conn.commit()
        affected = cursor.rowcount
        cursor.close()
        conn.close()
        return affected > 0

    @staticmethod
    def contar(filial_id):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "SELECT COUNT(*) FROM clientes WHERE filial_id = %s",
                (filial_id,),
            )
            result = cursor.fetchone()
            return result[0] if result else 0
        finally:
            cursor.close()
            conn.close()