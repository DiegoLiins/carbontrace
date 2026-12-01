-- CarbonTrace - VIEWs de leitura para relatórios e auditoria.
-- Executar depois de 01_schema_consolidado.sql e 02_ajustes_aplicacao.sql.
-- As VIEWs não guardam dados: cada consulta lê as tabelas originais.

USE carbontrace;

-- 1. Origem de cada crédito: projeto, empresa dona e certificadora.
CREATE OR REPLACE SQL SECURITY INVOKER VIEW vw_credito_origem AS
SELECT
    c.id_credito,
    c.codigo_rastreabilidade,
    c.quantidade_tco2e,
    c.status AS status_credito,
    c.data_emissao,
    p.id_projeto,
    p.nome AS projeto,
    p.tipo AS tipo_projeto,
    p.localizacao,
    e.razao_social AS empresa_dona,
    cert.nome AS certificadora
FROM credito c
JOIN projeto p ON p.id_projeto = c.id_projeto
JOIN empresa e ON e.id_empresa = p.id_empresa
LEFT JOIN certificadora cert ON cert.id_certificadora = p.id_certificadora;

-- 2. Saldo de cada empresa por crédito.
CREATE OR REPLACE SQL SECURITY INVOKER VIEW vw_saldo_carteira AS
SELECT
    e.id_empresa,
    e.razao_social AS empresa,
    c.codigo_rastreabilidade,
    p.nome AS projeto,
    cc.quantidade_disponivel,
    cc.quantidade_bloqueada,
    cc.quantidade_disponivel + cc.quantidade_bloqueada AS quantidade_total,
    cc.atualizado_em
FROM carteira_credito cc
JOIN empresa e ON e.id_empresa = cc.id_empresa
JOIN credito c ON c.id_credito = cc.id_credito
JOIN projeto p ON p.id_projeto = c.id_projeto;

-- 3. Compras do pedido até a auditoria e o HASH do ledger.
CREATE OR REPLACE SQL SECURITY INVOKER VIEW vw_compras_auditadas AS
SELECT
    t.id_transacao,
    t.data_transacao,
    t.status AS status_transacao,
    ev.razao_social AS vendedor,
    ec.razao_social AS comprador,
    c.codigo_rastreabilidade,
    i.quantidade,
    i.preco_unitario,
    i.quantidade * i.preco_unitario AS valor_total,
    a.resultado AS resultado_auditoria,
    a.data_auditoria,
    h.hash_atual
FROM transacao t
JOIN item_transacao i ON i.id_transacao = t.id_transacao
JOIN credito c ON c.id_credito = i.id_credito
LEFT JOIN empresa ev ON ev.id_empresa = t.id_empresa_origem
LEFT JOIN empresa ec ON ec.id_empresa = t.id_empresa_destino
LEFT JOIN auditoria_transacao a ON a.id_transacao = t.id_transacao
LEFT JOIN historico_ledger h ON h.id_transacao = t.id_transacao
WHERE t.tipo = 'COMPRA_VENDA';
