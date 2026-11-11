-- =====================================================================
-- CarbonTrace — SCHEMA PROVISÓRIO (ambiente de desenvolvimento/testes)
-- ---------------------------------------------------------------------
-- A modelagem oficial (DER, 3FN, triggers, views, procedures, índices,
-- privilégios, backup) é responsabilidade do integrante de Banco de Dados.
-- Este arquivo existe apenas para que a aplicação rode localmente e os
-- testes de integração sejam executados. Ele segue o contrato descrito em
-- docs/contrato-integracao.md e deve ser substituído pelo script oficial.
-- =====================================================================

SET NAMES utf8mb4;

CREATE TABLE IF NOT EXISTS usuarios (
    id            INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    nome          VARCHAR(120)  NOT NULL,
    email         VARCHAR(160)  NOT NULL,
    senha_hash    VARCHAR(255)  NOT NULL,
    perfil        ENUM('ADMIN','VENDEDOR','COMPRADOR','AUDITOR') NOT NULL,
    ativo         BOOLEAN       NOT NULL DEFAULT TRUE,
    criado_em     DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_usuarios_email UNIQUE (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS projetos (
    id               INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    nome             VARCHAR(160)  NOT NULL,
    descricao        TEXT          NULL,
    tipo             ENUM('REFLORESTAMENTO','ENERGIA_RENOVAVEL','EFICIENCIA_ENERGETICA',
                          'CONSERVACAO_FLORESTAL','AGRICULTURA','RESIDUOS','OUTRO') NOT NULL,
    localizacao      VARCHAR(160)  NOT NULL,
    metodologia      VARCHAR(120)  NULL,
    area_hectares    DECIMAL(12,2) NULL,
    status           ENUM('ATIVO','INATIVO') NOT NULL DEFAULT 'ATIVO',
    proprietario_id  INT UNSIGNED  NOT NULL,
    criado_em        DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    atualizado_em    DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_projetos_proprietario FOREIGN KEY (proprietario_id) REFERENCES usuarios(id),
    INDEX idx_projetos_proprietario (proprietario_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS creditos (
    id                INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    codigo_serial     VARCHAR(64)   NOT NULL,
    projeto_id        INT UNSIGNED  NOT NULL,
    ano_referencia    SMALLINT UNSIGNED NOT NULL,
    toneladas_co2     DECIMAL(12,2) NOT NULL,
    status            ENUM('PENDENTE','VALIDADO','REJEITADO','VENDIDO') NOT NULL DEFAULT 'PENDENTE',
    proprietario_id   INT UNSIGNED  NOT NULL,
    preco_tonelada    DECIMAL(12,2) NULL,
    a_venda           BOOLEAN       NOT NULL DEFAULT FALSE,
    hash_registro     CHAR(64)      NOT NULL,
    criado_em         DATETIME      NOT NULL,
    CONSTRAINT uq_creditos_serial UNIQUE (codigo_serial),
    CONSTRAINT fk_creditos_projeto FOREIGN KEY (projeto_id) REFERENCES projetos(id),
    CONSTRAINT fk_creditos_proprietario FOREIGN KEY (proprietario_id) REFERENCES usuarios(id),
    CONSTRAINT ck_creditos_toneladas CHECK (toneladas_co2 > 0),
    CONSTRAINT ck_creditos_preco CHECK (preco_tonelada IS NULL OR preco_tonelada > 0),
    INDEX idx_creditos_status (status),
    INDEX idx_creditos_projeto (projeto_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS validacoes (
    id             INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    credito_id     INT UNSIGNED NOT NULL,
    auditor_id     INT UNSIGNED NOT NULL,
    resultado      ENUM('APROVADO','REJEITADO') NOT NULL,
    parecer        VARCHAR(1000) NULL,
    hash_registro  CHAR(64)     NOT NULL,
    criado_em      DATETIME     NOT NULL,
    CONSTRAINT uq_validacoes_credito UNIQUE (credito_id),
    CONSTRAINT fk_validacoes_credito FOREIGN KEY (credito_id) REFERENCES creditos(id),
    CONSTRAINT fk_validacoes_auditor FOREIGN KEY (auditor_id) REFERENCES usuarios(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- UNIQUE(credito_id) impede, no nível do banco, que um crédito seja vendido mais de uma vez (RF06).
CREATE TABLE IF NOT EXISTS transacoes (
    id              INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    codigo          VARCHAR(64)   NOT NULL,
    credito_id      INT UNSIGNED  NOT NULL,
    vendedor_id     INT UNSIGNED  NOT NULL,
    comprador_id    INT UNSIGNED  NOT NULL,
    toneladas_co2   DECIMAL(12,2) NOT NULL,
    preco_tonelada  DECIMAL(12,2) NOT NULL,
    valor_total     DECIMAL(14,2) NOT NULL,
    hash_registro   CHAR(64)      NOT NULL,
    criado_em       DATETIME      NOT NULL,
    CONSTRAINT uq_transacoes_codigo UNIQUE (codigo),
    CONSTRAINT uq_transacoes_credito UNIQUE (credito_id),
    CONSTRAINT fk_transacoes_credito FOREIGN KEY (credito_id) REFERENCES creditos(id),
    CONSTRAINT fk_transacoes_vendedor FOREIGN KEY (vendedor_id) REFERENCES usuarios(id),
    CONSTRAINT fk_transacoes_comprador FOREIGN KEY (comprador_id) REFERENCES usuarios(id),
    CONSTRAINT ck_transacoes_partes CHECK (vendedor_id <> comprador_id),
    INDEX idx_transacoes_criado_em (criado_em)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Cadeia de HASH (ledger) encadeando todos os registros protegidos.
CREATE TABLE IF NOT EXISTS registros_hash (
    id             BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    entidade       ENUM('CREDITO','VALIDACAO','TRANSACAO') NOT NULL,
    entidade_id    INT UNSIGNED NOT NULL,
    hash_registro  CHAR(64)     NOT NULL,
    hash_anterior  CHAR(64)     NOT NULL,
    hash_atual     CHAR(64)     NOT NULL,
    criado_em      DATETIME     NOT NULL,
    CONSTRAINT uq_registros_hash_entidade UNIQUE (entidade, entidade_id),
    CONSTRAINT uq_registros_hash_atual UNIQUE (hash_atual)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS auditorias_hash (
    id                 INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    executado_por      INT UNSIGNED NOT NULL,
    total_registros    INT UNSIGNED NOT NULL,
    registros_integros INT UNSIGNED NOT NULL,
    divergencias       INT UNSIGNED NOT NULL,
    integro            BOOLEAN      NOT NULL,
    detalhes           JSON         NULL,
    criado_em          DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_auditorias_usuario FOREIGN KEY (executado_por) REFERENCES usuarios(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- Triggers de imutabilidade (RNF01)
-- ---------------------------------------------------------------------
DROP TRIGGER IF EXISTS trg_creditos_bloqueia_update;
DROP TRIGGER IF EXISTS trg_creditos_bloqueia_delete;
DROP TRIGGER IF EXISTS trg_creditos_impede_revenda;
DROP TRIGGER IF EXISTS trg_validacoes_bloqueia_update;
DROP TRIGGER IF EXISTS trg_validacoes_bloqueia_delete;
DROP TRIGGER IF EXISTS trg_transacoes_bloqueia_update;
DROP TRIGGER IF EXISTS trg_transacoes_bloqueia_delete;
DROP TRIGGER IF EXISTS trg_registros_hash_bloqueia_update;
DROP TRIGGER IF EXISTS trg_registros_hash_bloqueia_delete;
DROP TRIGGER IF EXISTS trg_auditorias_bloqueia_update;
DROP TRIGGER IF EXISTS trg_auditorias_bloqueia_delete;

DELIMITER $$

-- Créditos: apenas status, proprietário, preço e flag de venda podem mudar;
-- dados de geração e o HASH são imutáveis. Crédito VENDIDO não volta a outro status.
CREATE TRIGGER trg_creditos_bloqueia_update BEFORE UPDATE ON creditos
FOR EACH ROW
BEGIN
    IF NEW.codigo_serial <> OLD.codigo_serial
       OR NEW.projeto_id <> OLD.projeto_id
       OR NEW.ano_referencia <> OLD.ano_referencia
       OR NEW.toneladas_co2 <> OLD.toneladas_co2
       OR NEW.hash_registro <> OLD.hash_registro
       OR NEW.criado_em <> OLD.criado_em THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Registro imutavel: dados de geracao do credito nao podem ser alterados';
    END IF;
    IF OLD.status = 'VENDIDO' AND (NEW.status <> 'VENDIDO' OR NEW.proprietario_id <> OLD.proprietario_id OR NEW.a_venda = TRUE) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Credito ja vendido nao pode ser negociado novamente';
    END IF;
END$$

CREATE TRIGGER trg_creditos_bloqueia_delete BEFORE DELETE ON creditos
FOR EACH ROW
BEGIN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Registro imutavel: creditos nao podem ser excluidos';
END$$

CREATE TRIGGER trg_validacoes_bloqueia_update BEFORE UPDATE ON validacoes
FOR EACH ROW
BEGIN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Registro imutavel: validacoes nao podem ser alteradas';
END$$

CREATE TRIGGER trg_validacoes_bloqueia_delete BEFORE DELETE ON validacoes
FOR EACH ROW
BEGIN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Registro imutavel: validacoes nao podem ser excluidas';
END$$

CREATE TRIGGER trg_transacoes_bloqueia_update BEFORE UPDATE ON transacoes
FOR EACH ROW
BEGIN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Registro imutavel: transacoes nao podem ser alteradas';
END$$

CREATE TRIGGER trg_transacoes_bloqueia_delete BEFORE DELETE ON transacoes
FOR EACH ROW
BEGIN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Registro imutavel: transacoes nao podem ser excluidas';
END$$

CREATE TRIGGER trg_registros_hash_bloqueia_update BEFORE UPDATE ON registros_hash
FOR EACH ROW
BEGIN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Registro imutavel: cadeia de hash nao pode ser alterada';
END$$

CREATE TRIGGER trg_registros_hash_bloqueia_delete BEFORE DELETE ON registros_hash
FOR EACH ROW
BEGIN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Registro imutavel: cadeia de hash nao pode ser excluida';
END$$

CREATE TRIGGER trg_auditorias_bloqueia_update BEFORE UPDATE ON auditorias_hash
FOR EACH ROW
BEGIN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Registro imutavel: auditorias nao podem ser alteradas';
END$$

CREATE TRIGGER trg_auditorias_bloqueia_delete BEFORE DELETE ON auditorias_hash
FOR EACH ROW
BEGIN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Registro imutavel: auditorias nao podem ser excluidas';
END$$

DELIMITER ;
