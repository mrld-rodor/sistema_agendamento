-- ============================================================
-- reset_db.sql — limpa tudo, mantém SÓ o admin em `usuarios`.
-- Após rodar, o banco fica zerado (pronto para dados novos).
-- ============================================================

-- 1. Limpar dados de negócio (ordem de dependência de FK)
DELETE FROM agendamentos;
DELETE FROM bloqueios_recorrentes;
DELETE FROM horarios_bloqueados;
DELETE FROM dias_bloqueados;
DELETE FROM horarios_trabalho;

-- 2. Usuários: apaga todos EXCETO o admin
DELETE FROM usuarios WHERE email <> 'admin@exemplo.com';

-- 3. Entidades base
DELETE FROM profissionais;
DELETE FROM servicos;
DELETE FROM clientes;

-- 4. Resetar AUTO_INCREMENT (para IDs novos começarem do 1)
ALTER TABLE agendamentos AUTO_INCREMENT = 1;
ALTER TABLE bloqueios_recorrentes AUTO_INCREMENT = 1;
ALTER TABLE horarios_bloqueados AUTO_INCREMENT = 1;
ALTER TABLE dias_bloqueados AUTO_INCREMENT = 1;
ALTER TABLE horarios_trabalho AUTO_INCREMENT = 1;
ALTER TABLE profissionais AUTO_INCREMENT = 1;
ALTER TABLE servicos AUTO_INCREMENT = 1;
ALTER TABLE clientes AUTO_INCREMENT = 1;