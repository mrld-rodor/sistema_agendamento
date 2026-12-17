-- ============================================================
-- 002_unique_constraints.sql
-- Previne duplicatas exatas em bloqueios.
-- Caveat: NULL em bloqueios_recorrentes não é comparado (semântica SQL).
-- ============================================================

ALTER TABLE horarios_bloqueados
  ADD CONSTRAINT uq_horarios_bloqueados
    UNIQUE (profissional_id, data, hora_inicio, hora_fim);

ALTER TABLE bloqueios_recorrentes
  ADD CONSTRAINT uq_bloqueios_recorrentes
    UNIQUE (profissional_id, dia_semana, hora_inicio, hora_fim, data_inicio, data_fim);