"""
Context manager para uso seguro de conexão + cursor MySQL.

Motivação:
  Todos os DAOs atuais seguem o padrão:
      conn = get_connection()
      cursor = conn.cursor()
      cursor.execute(...)
      conn.commit()
      cursor.close()
      conn.close()

  Sem try/finally, qualquer exceção entre get_connection() e close() deixa
  conexão e cursor abertos (connection leak). Sob carga, esgota o pool do
  MySQL. Este context manager elimina a classe inteira do problema.

Uso:
    from utils.db import db_cursor

    # LEITURA (dict cursor)
    with db_cursor(dictionary=True) as (conn, cur):
        cur.execute("SELECT * FROM clientes WHERE id = %s", (cid,))
        row = cur.fetchone()
    # Ao sair do with: cursor e conn fechados. Sem commit necessário (SELECT).

    # ESCRITA (commit automático no sucesso; rollback em exceção)
    with db_cursor() as (conn, cur):
        cur.execute("INSERT INTO clientes (nome) VALUES (%s)", (nome,))
        new_id = cur.lastrowid
    # Ao sair do with (sem exceção): commit + close automáticos.
    # Se exceção: rollback + close; a exceção é re-lançada.

Importante: dentro do bloco NÃO chame conn.commit() nem conn.close().
O context manager cuida disso. Chamadas manuais quebram a atomicidade
(um commit manual dentro do with impede o rollback do bloco inteiro).
"""
from contextlib import contextmanager

from database.connection import get_connection


@contextmanager
def db_cursor(dictionary: bool = False):
    """
    Abre conexão + cursor e garante fechamento.

    Args:
        dictionary: se True, usa cursor(dictionary=True) — retorna linhas como dict.

    Yields:
        (conn, cursor) — conexão e cursor prontos para uso.

    Comportamento:
        - Sucesso: commit + close de cursor e conexão.
        - Exceção: rollback + close de cursor e conexão + re-raise.
        - Falha em rollback: suprimida para não mascarar a exceção original.
    """
    conn = get_connection()
    cursor = conn.cursor(dictionary=dictionary) if dictionary else conn.cursor()
    try:
        yield conn, cursor
        conn.commit()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            # Não mascara a exceção original com erro do rollback.
            pass
        raise
    finally:
        try:
            cursor.close()
        finally:
            conn.close()