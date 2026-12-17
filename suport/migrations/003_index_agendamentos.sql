-- ============================================================
-- 003_index_agendamentos.sql
-- Índice composto para acelerar consultas de agenda por
-- profissional + data (buscar_do_dia, listar_semana, verificar_conflito).
-- ============================================================

ALTER TABLE agendamentos
  ADD INDEX idx_agendamentos_prof_data (profissional_id, data_hora);