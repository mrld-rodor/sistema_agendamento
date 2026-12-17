-- ============================================================
-- seed_dev.sql — dados realistas para desenvolvimento
-- Substitui os dados fictícios do sistema_back_up.sql
-- NÃO toca em `usuarios` (admin e cliente já existem)
-- ============================================================

-- 1. Limpar dados de negócio (ordem de dependência de FK)
DELETE FROM agendamentos;
DELETE FROM bloqueios_recorrentes;
DELETE FROM horarios_bloqueados;
DELETE FROM dias_bloqueados;
DELETE FROM horarios_trabalho;
DELETE FROM profissionais;
DELETE FROM servicos;
DELETE FROM clientes;

-- 2. Resetar IDs (para começar limpo)
ALTER TABLE agendamentos AUTO_INCREMENT = 1;
ALTER TABLE bloqueios_recorrentes AUTO_INCREMENT = 1;
ALTER TABLE horarios_bloqueados AUTO_INCREMENT = 1;
ALTER TABLE dias_bloqueados AUTO_INCREMENT = 1;
ALTER TABLE horarios_trabalho AUTO_INCREMENT = 1;
ALTER TABLE profissionais AUTO_INCREMENT = 1;
ALTER TABLE servicos AUTO_INCREMENT = 1;
ALTER TABLE clientes AUTO_INCREMENT = 1;

-- 3. Profissionais
INSERT INTO profissionais (nome, especialidade, email, telefone, intervalo_minutos, ativo) VALUES
('Ana Cabelereira', 'Cabeleireira', 'ana@exemplo.com',   '11999990001', 15, 1),
('Bia Massagista',  'Massagista',   'bia@exemplo.com',   '11999990002', 20, 1),
('Carla Manicure',  'Manicure',     'carla@exemplo.com', '11999990003', 10, 1);

-- 4. Serviços
INSERT INTO servicos (nome, descricao, duracao_minutos, preco, ativo) VALUES
('Corte feminino',       'Corte com tesoura e finalização',     45,  80.00, 1),
('Corte masculino',      'Corte com máquina e tesoura',         30,  50.00, 1),
('Escova',               'Escova modelada',                     60,  70.00, 1),
('Massagem relaxante',   'Massagem corporal relaxante',         60, 120.00, 1),
('Massagem terapêutica', 'Massagem terapêutica profunda',       90, 180.00, 1),
('Manicure',             'Cutilagem e esmaltação',              30,  40.00, 1),
('Pedicure',             'Cutilagem e esmaltação dos pés',      45,  50.00, 1);

-- 5. Clientes
INSERT INTO clientes (nome, email, telefone) VALUES
('Maria Silva', 'maria@exemplo.com',    '11988880001'),
('João Santos', 'joao@exemplo.com',     '11988880002'),
('Ana Costa',   'ana.costa@exemplo.com','11988880003');

-- 6. Jornadas de trabalho (horários diurnos realistas)
-- Ana Cabelereira (id=1): seg-sáb 09:00-18:00
INSERT INTO horarios_trabalho (profissional_id, dia_semana, hora_inicio, hora_fim) VALUES
(1, 0, '09:00:00', '18:00:00'),
(1, 1, '09:00:00', '18:00:00'),
(1, 2, '09:00:00', '18:00:00'),
(1, 3, '09:00:00', '18:00:00'),
(1, 4, '09:00:00', '18:00:00'),
(1, 5, '09:00:00', '18:00:00');

-- Bia Massagista (id=2): ter-sáb 10:00-20:00
INSERT INTO horarios_trabalho (profissional_id, dia_semana, hora_inicio, hora_fim) VALUES
(2, 1, '10:00:00', '20:00:00'),
(2, 2, '10:00:00', '20:00:00'),
(2, 3, '10:00:00', '20:00:00'),
(2, 4, '10:00:00', '20:00:00'),
(2, 5, '10:00:00', '20:00:00');

-- Carla Manicure (id=3): seg-sex 08:00-17:00
INSERT INTO horarios_trabalho (profissional_id, dia_semana, hora_inicio, hora_fim) VALUES
(3, 0, '08:00:00', '17:00:00'),
(3, 1, '08:00:00', '17:00:00'),
(3, 2, '08:00:00', '17:00:00'),
(3, 3, '08:00:00', '17:00:00'),
(3, 4, '08:00:00', '17:00:00');

-- 7. Reapontar o cliente mrldtecnology para Maria Silva (id=1)
--    (ele precisa de um cliente_id válido para o dashboard do cliente)
UPDATE usuarios SET cliente_id = 1 WHERE email = 'mrldtecnology@gmail.com';

-- Fim