-- CarbonTrace — schema oficial consolidado
--
-- Versão limpa do script carbontrace.sql entregue pelo responsável pelo banco.
-- Mesmas 19 tabelas, colunas, tipos, CHECKs, UNIQUEs e FKs (incluindo as FKs compostas),
-- num único CREATE TABLE final por tabela, sem SHOW/DESCRIBE/renomeações e sem o
-- DROP CHECK repetido da linha 592. Constraints passam a ter nome explícito.
-- O original continua em carbontrace.sql, sem edição.


CREATE TABLE perfil (
    id_perfil INT AUTO_INCREMENT,
    nome VARCHAR(50) NOT NULL,
    descricao VARCHAR(255),
    PRIMARY KEY (id_perfil),
    CONSTRAINT uk_perfil_nome UNIQUE (nome)
) ENGINE = InnoDB;

INSERT INTO perfil (nome, descricao) VALUES
('ADMINISTRADOR', 'Gerencia a plataforma'),
('VENDEDOR', 'Gerencia projetos e comercializa créditos'),
('COMPRADOR', 'Adquire créditos de carbono'),
('AUDITOR', 'Audita transferências de créditos');

CREATE TABLE empresa (
    id_empresa INT AUTO_INCREMENT,
    razao_social VARCHAR(150) NOT NULL,
    nome_fantasia VARCHAR(150),
    cnpj CHAR(14) NOT NULL,
    email VARCHAR(150),
    data_cadastro DATETIME DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(20) NOT NULL DEFAULT 'PENDENTE',
    PRIMARY KEY (id_empresa),
    CONSTRAINT uk_empresa_cnpj UNIQUE (cnpj),
    CONSTRAINT chk_empresa_status CHECK (status IN ('PENDENTE', 'ATIVA', 'INATIVA'))
) ENGINE = InnoDB;

CREATE TABLE usuario (
    id_usuario INT AUTO_INCREMENT,
    id_perfil INT NOT NULL,
    id_empresa INT,
    nome VARCHAR(150) NOT NULL,
    cpf CHAR(11) NOT NULL,
    email VARCHAR(150) NOT NULL,
    senha_hash VARCHAR(255) NOT NULL,
    ativo BOOLEAN NOT NULL DEFAULT TRUE,
    criado_em DATETIME DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id_usuario),
    CONSTRAINT uk_usuario_cpf UNIQUE (cpf),
    CONSTRAINT uk_usuario_email UNIQUE (email),
    CONSTRAINT fk_usuario_perfil FOREIGN KEY (id_perfil) REFERENCES perfil(id_perfil),
    CONSTRAINT fk_usuario_empresa FOREIGN KEY (id_empresa) REFERENCES empresa(id_empresa)
) ENGINE = InnoDB;

CREATE TABLE certificadora (
    id_certificadora INT AUTO_INCREMENT,
    nome VARCHAR(150) NOT NULL,
    cnpj CHAR(14) NOT NULL,
    licenca VARCHAR(100),
    email VARCHAR(150),
    site VARCHAR(255),
    pais VARCHAR(60) NOT NULL,
    data_cadastro DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status ENUM('ATIVA', 'INATIVA') NOT NULL DEFAULT 'ATIVA',
    PRIMARY KEY (id_certificadora),
    CONSTRAINT uk_certificadora_cnpj UNIQUE (cnpj),
    CONSTRAINT uk_certificadora_licenca UNIQUE (licenca)
) ENGINE = InnoDB;

CREATE TABLE endereco (
    id_endereco INT AUTO_INCREMENT,
    id_empresa INT,
    id_usuario INT,
    cep CHAR(8) NOT NULL,
    logradouro VARCHAR(150) NOT NULL,
    numero VARCHAR(20) NOT NULL,
    complemento VARCHAR(100),
    bairro VARCHAR(100) NOT NULL,
    cidade VARCHAR(100) NOT NULL,
    estado CHAR(2) NOT NULL,
    pais VARCHAR(60) NOT NULL,
    tipo VARCHAR(30) NOT NULL,
    id_certificadora INT NULL,
    PRIMARY KEY (id_endereco),
    CONSTRAINT uk_endereco_usuario UNIQUE (id_usuario),
    CONSTRAINT fk_endereco_empresa FOREIGN KEY (id_empresa) REFERENCES empresa(id_empresa),
    CONSTRAINT fk_endereco_usuario FOREIGN KEY (id_usuario) REFERENCES usuario(id_usuario),
    CONSTRAINT fk_endereco_certificadora FOREIGN KEY (id_certificadora) REFERENCES certificadora(id_certificadora),
    CONSTRAINT chk_endereco_proprietario CHECK (
        (id_empresa IS NOT NULL AND id_usuario IS NULL AND id_certificadora IS NULL)
        OR (id_empresa IS NULL AND id_usuario IS NOT NULL AND id_certificadora IS NULL)
        OR (id_empresa IS NULL AND id_usuario IS NULL AND id_certificadora IS NOT NULL)
    )
) ENGINE = InnoDB;

CREATE TABLE telefone (
    id_telefone INT AUTO_INCREMENT,
    id_empresa INT,
    id_usuario INT,
    numero VARCHAR(20) NOT NULL,
    tipo ENUM('CELULAR', 'FIXO') NOT NULL,
    principal BOOLEAN NOT NULL DEFAULT FALSE,
    id_certificadora INT NULL,
    PRIMARY KEY (id_telefone),
    CONSTRAINT uk_telefone_usuario UNIQUE (id_usuario),
    CONSTRAINT fk_telefone_empresa FOREIGN KEY (id_empresa) REFERENCES empresa(id_empresa),
    CONSTRAINT fk_telefone_usuario FOREIGN KEY (id_usuario) REFERENCES usuario(id_usuario),
    CONSTRAINT fk_telefone_certificadora FOREIGN KEY (id_certificadora) REFERENCES certificadora(id_certificadora),
    CONSTRAINT chk_telefone_proprietario CHECK (
        (id_empresa IS NOT NULL AND id_usuario IS NULL AND id_certificadora IS NULL)
        OR (id_empresa IS NULL AND id_usuario IS NOT NULL AND id_certificadora IS NULL)
        OR (id_empresa IS NULL AND id_usuario IS NULL AND id_certificadora IS NOT NULL)
    )
) ENGINE = InnoDB;

CREATE TABLE metodologia (
    id_metodologia INT AUTO_INCREMENT,
    nome VARCHAR(150) NOT NULL,
    versao VARCHAR(30) NOT NULL,
    descricao TEXT,
    ativo BOOLEAN NOT NULL DEFAULT TRUE,
    PRIMARY KEY (id_metodologia),
    CONSTRAINT uk_metodologia_nome_versao UNIQUE (nome, versao)
) ENGINE = InnoDB;

CREATE TABLE projeto (
    id_projeto INT AUTO_INCREMENT,
    id_empresa INT NOT NULL,
    id_certificadora INT,
    id_usuario_responsavel INT NOT NULL,
    nome VARCHAR(150) NOT NULL,
    descricao TEXT,
    tipo VARCHAR(50),
    localizacao VARCHAR(255),
    area_hectares DECIMAL(12,2),
    data_inicio DATE,
    data_termino_prevista DATE,
    data_termino_real DATE,
    status ENUM('EM_ANALISE', 'AGUARDANDO_CERTIFICACAO', 'APROVADO', 'REJEITADO', 'SUSPENSO')
        NOT NULL DEFAULT 'EM_ANALISE',
    criado_em DATETIME DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id_projeto),
    CONSTRAINT fk_projeto_empresa FOREIGN KEY (id_empresa) REFERENCES empresa(id_empresa),
    CONSTRAINT fk_projeto_certificadora FOREIGN KEY (id_certificadora) REFERENCES certificadora(id_certificadora),
    CONSTRAINT fk_projeto_usuario FOREIGN KEY (id_usuario_responsavel) REFERENCES usuario(id_usuario)
) ENGINE = InnoDB;

CREATE TABLE projeto_metodologia (
    id_projeto INT NOT NULL,
    id_metodologia INT NOT NULL,
    data_associacao DATE NOT NULL,
    PRIMARY KEY (id_projeto, id_metodologia),
    CONSTRAINT fk_pm_projeto FOREIGN KEY (id_projeto) REFERENCES projeto(id_projeto),
    CONSTRAINT fk_pm_metodologia FOREIGN KEY (id_metodologia) REFERENCES metodologia(id_metodologia)
) ENGINE = InnoDB;

CREATE TABLE monitoramento (
    id_monitoramento INT AUTO_INCREMENT,
    id_projeto INT NOT NULL,
    periodo_inicio DATE NOT NULL,
    periodo_fim DATE NOT NULL,
    descricao TEXT NULL,
    status ENUM('EM_ANDAMENTO', 'CONCLUIDO', 'APROVADO', 'REPROVADO') NOT NULL DEFAULT 'EM_ANDAMENTO',
    detalhamento_status TEXT NULL,
    registrado_em DATETIME DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id_monitoramento),
    CONSTRAINT uk_monitoramento_projeto UNIQUE (id_monitoramento, id_projeto),
    CONSTRAINT fk_monitoramento_projeto FOREIGN KEY (id_projeto) REFERENCES projeto(id_projeto),
    CONSTRAINT chk_monitoramento_periodo CHECK (periodo_fim >= periodo_inicio)
) ENGINE = InnoDB;

CREATE TABLE registro_emissao (
    id_registro INT AUTO_INCREMENT,
    id_monitoramento INT NOT NULL,
    tipo ENUM('EMISSAO', 'REDUCAO', 'REMOCAO') NOT NULL,
    quantidade_tco2e DECIMAL(15,4) NOT NULL,
    data_registro DATE NOT NULL,
    descricao TEXT NULL,
    PRIMARY KEY (id_registro),
    CONSTRAINT fk_registro_emissao_monitoramento FOREIGN KEY (id_monitoramento) REFERENCES monitoramento(id_monitoramento),
    CONSTRAINT chk_registro_emissao_quantidade CHECK (quantidade_tco2e > 0)
) ENGINE = InnoDB;

CREATE TABLE evidencia (
    id_evidencia INT AUTO_INCREMENT,
    id_projeto INT NOT NULL,
    id_monitoramento INT NULL,
    titulo VARCHAR(150) NOT NULL,
    descricao TEXT NULL,
    tipo VARCHAR(50) NOT NULL,
    caminho_arquivo VARCHAR(500) NOT NULL,
    data_envio DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id_evidencia),
    CONSTRAINT fk_evidencia_projeto FOREIGN KEY (id_projeto) REFERENCES projeto(id_projeto),
    CONSTRAINT fk_evidencia_monitoramento_projeto FOREIGN KEY (id_monitoramento, id_projeto)
        REFERENCES monitoramento(id_monitoramento, id_projeto)
) ENGINE = InnoDB;

CREATE TABLE credito (
    id_credito INT AUTO_INCREMENT,
    id_projeto INT NOT NULL,
    id_monitoramento INT NULL,
    codigo_rastreabilidade VARCHAR(100) NOT NULL,
    quantidade_tco2e DECIMAL(15,4) NOT NULL,
    origem_emissao ENUM('APROVACAO_PROJETO', 'MONITORAMENTO') NOT NULL,
    data_emissao DATE NOT NULL,
    status ENUM('DISPONIVEL', 'RESERVADO', 'VENDIDO', 'CANCELADO') NOT NULL DEFAULT 'DISPONIVEL',
    PRIMARY KEY (id_credito),
    CONSTRAINT uk_credito_codigo UNIQUE (codigo_rastreabilidade),
    CONSTRAINT fk_credito_projeto FOREIGN KEY (id_projeto) REFERENCES projeto(id_projeto),
    CONSTRAINT fk_credito_monitoramento_projeto FOREIGN KEY (id_monitoramento, id_projeto)
        REFERENCES monitoramento(id_monitoramento, id_projeto),
    CONSTRAINT chk_credito_quantidade CHECK (quantidade_tco2e > 0),
    CONSTRAINT chk_credito_origem CHECK (
        (origem_emissao = 'APROVACAO_PROJETO' AND id_monitoramento IS NULL)
        OR (origem_emissao = 'MONITORAMENTO' AND id_monitoramento IS NOT NULL)
    )
) ENGINE = InnoDB;

CREATE TABLE carteira_credito (
    id_carteira_credito INT AUTO_INCREMENT,
    id_empresa INT NOT NULL,
    id_credito INT NOT NULL,
    quantidade_disponivel DECIMAL(15,4) NOT NULL DEFAULT 0,
    quantidade_bloqueada DECIMAL(15,4) NOT NULL DEFAULT 0,
    atualizado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id_carteira_credito),
    CONSTRAINT uk_carteira_empresa_credito UNIQUE (id_empresa, id_credito),
    CONSTRAINT fk_carteira_empresa FOREIGN KEY (id_empresa) REFERENCES empresa(id_empresa),
    CONSTRAINT fk_carteira_credito FOREIGN KEY (id_credito) REFERENCES credito(id_credito),
    CONSTRAINT chk_carteira_disponivel CHECK (quantidade_disponivel >= 0),
    CONSTRAINT chk_carteira_bloqueada CHECK (quantidade_bloqueada >= 0)
) ENGINE = InnoDB;

CREATE TABLE transacao (
    id_transacao INT AUTO_INCREMENT,
    id_empresa_origem INT NOT NULL,
    id_empresa_destino INT NOT NULL,
    id_usuario INT NOT NULL,
    tipo ENUM('COMPRA_VENDA', 'TRANSFERENCIA') NOT NULL,
    status ENUM('PENDENTE', 'CONCLUIDA', 'CANCELADA') NOT NULL DEFAULT 'PENDENTE',
    data_transacao DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    descricao TEXT NULL,
    PRIMARY KEY (id_transacao),
    CONSTRAINT fk_transacao_empresa_origem FOREIGN KEY (id_empresa_origem) REFERENCES empresa(id_empresa),
    CONSTRAINT fk_transacao_empresa_destino FOREIGN KEY (id_empresa_destino) REFERENCES empresa(id_empresa),
    CONSTRAINT fk_transacao_usuario FOREIGN KEY (id_usuario) REFERENCES usuario(id_usuario),
    CONSTRAINT chk_transacao_empresas CHECK (id_empresa_origem <> id_empresa_destino)
) ENGINE = InnoDB;

CREATE TABLE item_transacao (
    id_item_transacao INT AUTO_INCREMENT,
    id_transacao INT NOT NULL,
    id_credito INT NOT NULL,
    quantidade DECIMAL(15,4) NOT NULL,
    PRIMARY KEY (id_item_transacao),
    CONSTRAINT uk_item_transacao_credito UNIQUE (id_transacao, id_credito),
    CONSTRAINT fk_item_transacao_transacao FOREIGN KEY (id_transacao) REFERENCES transacao(id_transacao),
    CONSTRAINT fk_item_transacao_credito FOREIGN KEY (id_credito) REFERENCES credito(id_credito),
    CONSTRAINT chk_item_transacao_quantidade CHECK (quantidade > 0)
) ENGINE = InnoDB;

CREATE TABLE auditoria_transacao (
    id_auditoria INT AUTO_INCREMENT,
    id_transacao INT NOT NULL,
    id_usuario INT NOT NULL,
    resultado ENUM('PENDENTE', 'APROVADA', 'REPROVADA') NOT NULL DEFAULT 'PENDENTE',
    parecer TEXT NULL,
    data_auditoria DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id_auditoria),
    CONSTRAINT fk_auditoria_transacao FOREIGN KEY (id_transacao) REFERENCES transacao(id_transacao),
    CONSTRAINT fk_auditoria_usuario FOREIGN KEY (id_usuario) REFERENCES usuario(id_usuario)
) ENGINE = InnoDB;

-- A tabela, sozinha, não constitui blockchain: o backend gera e valida os hashes.
CREATE TABLE historico_ledger (
    id_historico BIGINT AUTO_INCREMENT,
    id_transacao INT NOT NULL,
    hash_anterior CHAR(64) NULL,
    hash_atual CHAR(64) NOT NULL,
    dados_registro JSON NOT NULL,
    registrado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id_historico),
    CONSTRAINT uk_ledger_hash_atual UNIQUE (hash_atual),
    CONSTRAINT fk_ledger_transacao FOREIGN KEY (id_transacao) REFERENCES transacao(id_transacao)
) ENGINE = InnoDB;

CREATE TABLE log_auditoria (
    id_log BIGINT AUTO_INCREMENT,
    id_usuario INT NULL,
    acao VARCHAR(100) NOT NULL,
    entidade VARCHAR(100) NOT NULL,
    id_registro_afetado VARCHAR(100) NULL,
    detalhes JSON NULL,
    data_hora DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    endereco_ip VARCHAR(45) NULL,
    PRIMARY KEY (id_log),
    CONSTRAINT fk_log_usuario FOREIGN KEY (id_usuario) REFERENCES usuario(id_usuario)
) ENGINE = InnoDB;
