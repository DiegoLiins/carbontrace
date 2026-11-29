-- CarbonTrace — ajustes da aplicação sobre o schema oficial
--
-- Autorizados pelo Diego em 15/11/2026 para revisão do responsável pelo banco:
--   1. anúncio (oferta) com preço;
--   2. login da certificadora (perfil CERTIFICADORA + usuario.id_certificadora);
--   3. triggers que impedem apagar transações e históricos.
-- Executar depois de 01_schema_consolidado.sql.


-- 2. Login da certificadora -------------------------------------------------

INSERT INTO perfil (nome, descricao)
VALUES ('CERTIFICADORA', 'Avalia projetos e monitoramentos em nome de uma certificadora');

ALTER TABLE usuario
    ADD COLUMN id_certificadora INT NULL AFTER id_empresa,
    ADD CONSTRAINT fk_usuario_certificadora FOREIGN KEY (id_certificadora) REFERENCES certificadora(id_certificadora),
    ADD CONSTRAINT chk_usuario_vinculo CHECK (id_empresa IS NULL OR id_certificadora IS NULL);

-- 1. Anúncios com preço -------------------------------------------------------

-- Um anúncio oferece parte (ou todo) o saldo de uma empresa em um crédito.
-- A FK composta garante que a empresa possui carteira desse crédito.
CREATE TABLE oferta (
    id_oferta INT AUTO_INCREMENT,
    id_empresa INT NOT NULL,
    id_credito INT NOT NULL,
    id_usuario INT NOT NULL,
    quantidade_ofertada DECIMAL(15,4) NOT NULL,
    quantidade_restante DECIMAL(15,4) NOT NULL,
    preco_tco2e DECIMAL(12,2) NOT NULL,
    status ENUM('ATIVA', 'ENCERRADA', 'CANCELADA') NOT NULL DEFAULT 'ATIVA',
    criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    atualizado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id_oferta),
    CONSTRAINT fk_oferta_carteira FOREIGN KEY (id_empresa, id_credito)
        REFERENCES carteira_credito(id_empresa, id_credito),
    CONSTRAINT fk_oferta_credito FOREIGN KEY (id_credito) REFERENCES credito(id_credito),
    CONSTRAINT fk_oferta_usuario FOREIGN KEY (id_usuario) REFERENCES usuario(id_usuario),
    CONSTRAINT chk_oferta_quantidade CHECK (quantidade_ofertada > 0),
    CONSTRAINT chk_oferta_restante CHECK (quantidade_restante >= 0 AND quantidade_restante <= quantidade_ofertada),
    CONSTRAINT chk_oferta_preco CHECK (preco_tco2e > 0)
) ENGINE = InnoDB;

CREATE INDEX idx_oferta_status ON oferta (status, id_credito);

ALTER TABLE transacao
    ADD COLUMN id_oferta INT NULL AFTER id_usuario,
    ADD CONSTRAINT fk_transacao_oferta FOREIGN KEY (id_oferta) REFERENCES oferta(id_oferta);

-- Preço por tCO2e no momento da compra (NULL em transferências sem valor).
ALTER TABLE item_transacao
    ADD COLUMN preco_unitario DECIMAL(12,2) NULL AFTER quantidade,
    ADD CONSTRAINT chk_item_transacao_preco CHECK (preco_unitario IS NULL OR preco_unitario > 0);

-- 3. Triggers de imutabilidade (RNF01) ---------------------------------------
-- Todas usam SQLSTATE '45000' (erro MySQL 1644).

DELIMITER $$

CREATE TRIGGER trg_transacao_bloqueia_delete BEFORE DELETE ON transacao
FOR EACH ROW
BEGIN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Transações não podem ser apagadas';
END$$

CREATE TRIGGER trg_transacao_bloqueia_update BEFORE UPDATE ON transacao
FOR EACH ROW
BEGIN
    IF OLD.status <> 'PENDENTE' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Transação concluída ou cancelada não pode ser alterada';
    END IF;
    IF NEW.id_empresa_origem <> OLD.id_empresa_origem OR NEW.id_empresa_destino <> OLD.id_empresa_destino
       OR NEW.id_usuario <> OLD.id_usuario OR NEW.tipo <> OLD.tipo THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Somente o status da transação pode ser alterado';
    END IF;
END$$

CREATE TRIGGER trg_item_transacao_bloqueia_delete BEFORE DELETE ON item_transacao
FOR EACH ROW
BEGIN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Itens de transação não podem ser apagados';
END$$

CREATE TRIGGER trg_item_transacao_bloqueia_update BEFORE UPDATE ON item_transacao
FOR EACH ROW
BEGIN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Itens de transação não podem ser alterados';
END$$

CREATE TRIGGER trg_ledger_bloqueia_delete BEFORE DELETE ON historico_ledger
FOR EACH ROW
BEGIN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'O histórico do ledger não pode ser apagado';
END$$

CREATE TRIGGER trg_ledger_bloqueia_update BEFORE UPDATE ON historico_ledger
FOR EACH ROW
BEGIN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'O histórico do ledger não pode ser alterado';
END$$

CREATE TRIGGER trg_auditoria_transacao_bloqueia_delete BEFORE DELETE ON auditoria_transacao
FOR EACH ROW
BEGIN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Auditorias de transação não podem ser apagadas';
END$$

CREATE TRIGGER trg_auditoria_transacao_bloqueia_update BEFORE UPDATE ON auditoria_transacao
FOR EACH ROW
BEGIN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Auditorias de transação não podem ser alteradas';
END$$

CREATE TRIGGER trg_log_auditoria_bloqueia_delete BEFORE DELETE ON log_auditoria
FOR EACH ROW
BEGIN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'O log de auditoria não pode ser apagado';
END$$

CREATE TRIGGER trg_log_auditoria_bloqueia_update BEFORE UPDATE ON log_auditoria
FOR EACH ROW
BEGIN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'O log de auditoria não pode ser alterado';
END$$

DELIMITER ;
