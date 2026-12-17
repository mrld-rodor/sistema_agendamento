-- ============================================================
-- 001_fks_cascade.sql (corrigido)
-- Política:
--   agendamentos          → RESTRICT (não toca — protege histórico)
--   dias_bloqueados       → CASCADE
--   horarios_bloqueados   → CASCADE
--   horarios_trabalho     → CASCADE
--   bloqueios_recorrentes → CASCADE (já correto)
--   usuarios              → SET NULL (já correto)
--
-- DROP e ADD em ALTER TABLE separados; nomes novos para evitar
-- o erro 121 do MariaDB.
-- ============================================================

-- dias_bloqueados
ALTER TABLE dias_bloqueados DROP FOREIGN KEY dias_bloqueados_ibfk_1;
ALTER TABLE dias_bloqueados
  ADD CONSTRAINT fk_dias_bloqueados_profissional
    FOREIGN KEY (profissional_id) REFERENCES profissionais(id) ON DELETE CASCADE;

-- horarios_bloqueados
ALTER TABLE horarios_bloqueados DROP FOREIGN KEY horarios_bloqueados_ibfk_1;
ALTER TABLE horarios_bloqueados
  ADD CONSTRAINT fk_horarios_bloqueados_profissional
    FOREIGN KEY (profissional_id) REFERENCES profissionais(id) ON DELETE CASCADE;

-- horarios_trabalho
ALTER TABLE horarios_trabalho DROP FOREIGN KEY horarios_trabalho_ibfk_1;
ALTER TABLE horarios_trabalho
  ADD CONSTRAINT fk_horarios_trabalho_profissional
    FOREIGN KEY (profissional_id) REFERENCES profissionais(id) ON DELETE CASCADE;