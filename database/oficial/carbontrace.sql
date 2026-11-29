use carbontrace;

-- Criando as tabelas base: perfil, usuario e  empresa

CREATE TABLE perfis (
    id_perfil INT AUTO_INCREMENT,
    nome VARCHAR(50) NOT NULL,
    descricao VARCHAR(255),

    PRIMARY KEY (id_perfil),
    UNIQUE (nome)
) ENGINE = InnoDB;

alter table perfis rename to perfil;

-- Funciona para definirmos o tipo de acesso de cada USUARIO

INSERT INTO perfil (nome, descricao)
VALUES
('ADMINISTRADOR', 'Gerencia a plataforma'),
('VENDEDOR', 'Gerencia projetos e comercializa créditos'),
('COMPRADOR', 'Adquire créditos de carbono'),
('AUDITOR', 'Audita transferências de créditos');

select * from perfil;



CREATE TABLE empresas (
    id_empresa INT AUTO_INCREMENT,
    razao_social VARCHAR(150) NOT NULL,
    nome_fantasia VARCHAR(150),
    cnpj CHAR(14) NOT NULL,
    email VARCHAR(150),
    data_cadastro DATETIME DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(20) NOT NULL DEFAULT 'PENDENTE',  -- retornar ativa ou inativa no back depois

    PRIMARY KEY (id_empresa),
    UNIQUE (cnpj),

    CHECK (status IN ('PENDENTE', 'ATIVA', 'INATIVA')
    )
) ENGINE = InnoDB;

alter table empresas rename to empresa;

describe empresa;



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
    UNIQUE (cpf),
    UNIQUE (email),

    FOREIGN KEY (id_perfil)
        REFERENCES perfil(id_perfil),

    FOREIGN KEY (id_empresa)
        REFERENCES empresa(id_empresa)
) ENGINE = InnoDB;

describe usuario;

-- tabelas auxiliares de telefone e endereco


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

    PRIMARY KEY (id_endereco),

    UNIQUE (id_usuario),

    FOREIGN KEY (id_empresa)
        REFERENCES empresa(id_empresa),

    FOREIGN KEY (id_usuario)
        REFERENCES usuario(id_usuario),

    CHECK (
        (id_empresa IS NOT NULL AND id_usuario IS NULL)
        OR
        (id_empresa IS NULL AND id_usuario IS NOT NULL)
    )
) ENGINE = InnoDB;

describe endereco;



CREATE TABLE telefone (
    id_telefone INT AUTO_INCREMENT,
    id_empresa INT,
    id_usuario INT,
    numero VARCHAR(20) NOT NULL,
   tipo ENUM(
    'CELULAR','FIXO'
	) NOT NULL,
    principal BOOLEAN NOT NULL DEFAULT FALSE,

    PRIMARY KEY (id_telefone),

    UNIQUE (id_usuario),

    FOREIGN KEY (id_empresa)
        REFERENCES empresa(id_empresa),

    FOREIGN KEY (id_usuario)
        REFERENCES usuario(id_usuario),

    CHECK (
        (id_empresa IS NOT NULL AND id_usuario IS NULL)
        OR
        (id_empresa IS NULL AND id_usuario IS NOT NULL)
    )
) ENGINE = InnoDB;



-- metodologia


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
    UNIQUE (cnpj),
    UNIQUE (licenca)
) ENGINE = InnoDB;


-- para receber endereco e telefone tambem

ALTER TABLE endereco
ADD COLUMN id_certificadora INT NULL,
ADD CONSTRAINT fk_endereco_certificadora
    FOREIGN KEY (id_certificadora)
    REFERENCES certificadora(id_certificadora);
    
SHOW CREATE TABLE endereco;
ALTER TABLE endereco
DROP CHECK endereco_chk_1;

ALTER TABLE endereco
ADD CONSTRAINT chk_endereco_proprietario
CHECK (
    (id_empresa IS NOT NULL AND id_usuario IS NULL AND id_certificadora IS NULL)
    OR
    (id_empresa IS NULL AND id_usuario IS NOT NULL AND id_certificadora IS NULL)
    OR
    (id_empresa IS NULL AND id_usuario IS NULL AND id_certificadora IS NOT NULL)
);

describe endereco;


ALTER TABLE telefone
ADD COLUMN id_certificadora INT NULL;
ALTER TABLE telefone
ADD CONSTRAINT fk_telefone_certificadora
FOREIGN KEY (id_certificadora)
REFERENCES certificadora(id_certificadora);

SHOW CREATE TABLE telefone;

ALTER TABLE telefone
DROP CHECK telefone_chk_1;

ALTER TABLE telefone
ADD CONSTRAINT chk_telefone_proprietario
CHECK (
    (id_empresa IS NOT NULL AND id_usuario IS NULL AND id_certificadora IS NULL)
    OR
    (id_empresa IS NULL AND id_usuario IS NOT NULL AND id_certificadora IS NULL)
    OR
    (id_empresa IS NULL AND id_usuario IS NULL AND id_certificadora IS NOT NULL)
);

-- metodologia(uma metodologia pode ser salva para usar em outros projetos)

CREATE TABLE metodologia (
    id_metodologia INT AUTO_INCREMENT,
    nome VARCHAR(150) NOT NULL,
    versao VARCHAR(30) NOT NULL,
    descricao TEXT,
    ativo BOOLEAN NOT NULL DEFAULT TRUE,

    PRIMARY KEY (id_metodologia),
    UNIQUE (nome, versao)
) ENGINE = InnoDB;


-- projeto (enum de status mostra a situacao do projeto)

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
    status ENUM(
        'EM_ANALISE',
        'AGUARDANDO_CERTIFICACAO',
        'APROVADO',
        'REJEITADO',
        'SUSPENSO'
    ) NOT NULL DEFAULT 'EM_ANALISE',
    criado_em DATETIME DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id_projeto),

    FOREIGN KEY (id_empresa)
        REFERENCES empresa(id_empresa),

    FOREIGN KEY (id_certificadora)
        REFERENCES certificadora(id_certificadora),

    FOREIGN KEY (id_usuario_responsavel)
        REFERENCES usuario(id_usuario)
) ENGINE = InnoDB;


-- assossiativa entre projeto e metodologia (N:N)


CREATE TABLE projeto_metodologia (
    id_projeto INT NOT NULL,
    id_metodologia INT NOT NULL,
    data_associacao DATE NOT NULL,

    PRIMARY KEY (id_projeto, id_metodologia),

    FOREIGN KEY (id_projeto)
        REFERENCES projeto(id_projeto),

    FOREIGN KEY (id_metodologia)
        REFERENCES metodologia(id_metodologia)
) ENGINE = InnoDB;


-- monitoramento, a que acompanha os resultados do projeto

CREATE TABLE monitoramento (
    id_monitoramento INT AUTO_INCREMENT,
    id_projeto INT NOT NULL,
    periodo_inicio DATE NOT NULL,
    periodo_fim DATE NOT NULL,
    descricao TEXT NULL,

    status ENUM(
        'EM_ANDAMENTO',
        'CONCLUIDO',
        'APROVADO',
        'REPROVADO'
    ) NOT NULL DEFAULT 'EM_ANDAMENTO',

    detalhamento_status TEXT NULL,
    registrado_em DATETIME DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id_monitoramento),

    FOREIGN KEY (id_projeto)
        REFERENCES projeto(id_projeto),

    CHECK (periodo_fim >= periodo_inicio)

) ENGINE = InnoDB;




-- registro_emissao - nos fala como foi a reducao de emissoes

CREATE TABLE registro_emissao (
    id_registro INT AUTO_INCREMENT,
    id_monitoramento INT NOT NULL,

    tipo ENUM(
        'EMISSAO',
        'REDUCAO',
        'REMOCAO'
    ) NOT NULL,

    quantidade_tco2e DECIMAL(15,4) NOT NULL,
    data_registro DATE NOT NULL,
    descricao TEXT NULL,

    PRIMARY KEY (id_registro),

    FOREIGN KEY (id_monitoramento)
        REFERENCES monitoramento(id_monitoramento),

    CHECK (quantidade_tco2e >= 0)

) ENGINE = InnoDB;

describe registro_emissao;

-- evidencias (pode ser de monitoramento ou de projetos - fotos, videos, documentos etc)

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

    FOREIGN KEY (id_projeto)
        REFERENCES projeto(id_projeto),

    FOREIGN KEY (id_monitoramento)
        REFERENCES monitoramento(id_monitoramento)

) ENGINE = InnoDB;



-- credito

CREATE TABLE credito (
    id_credito INT AUTO_INCREMENT,
    id_projeto INT NOT NULL,
    id_monitoramento INT NULL,

    codigo_rastreabilidade VARCHAR(100) NOT NULL UNIQUE,
    quantidade_tco2e DECIMAL(15,4) NOT NULL,

    origem_emissao ENUM(
        'APROVACAO_PROJETO',
        'MONITORAMENTO'
    ) NOT NULL,

    data_emissao DATE NOT NULL,

    status ENUM(
        'DISPONIVEL',
        'RESERVADO',
        'VENDIDO',
        'CANCELADO'
    ) NOT NULL DEFAULT 'DISPONIVEL',

    PRIMARY KEY (id_credito),

    FOREIGN KEY (id_projeto)
        REFERENCES projeto(id_projeto),

    FOREIGN KEY (id_monitoramento)
        REFERENCES monitoramento(id_monitoramento),

    CHECK (quantidade_tco2e > 0),

    CHECK (
        (origem_emissao = 'APROVACAO_PROJETO'
            AND id_monitoramento IS NULL)
        OR
        (origem_emissao = 'MONITORAMENTO'
            AND id_monitoramento IS NOT NULL)
    )

) ENGINE = InnoDB;


CREATE TABLE carteira_credito (
    id_carteira_credito INT AUTO_INCREMENT,
    id_empresa INT NOT NULL,
    id_credito INT NOT NULL,

    quantidade_disponivel DECIMAL(15,4) NOT NULL DEFAULT 0,
    quantidade_bloqueada DECIMAL(15,4) NOT NULL DEFAULT 0,

    atualizado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id_carteira_credito),

    FOREIGN KEY (id_empresa)
        REFERENCES empresa(id_empresa),

    FOREIGN KEY (id_credito)
        REFERENCES credito(id_credito),

    UNIQUE (id_empresa, id_credito),

    CHECK (quantidade_disponivel >= 0),
    CHECK (quantidade_bloqueada >= 0)

) ENGINE = InnoDB;


-- tarnsacao 

CREATE TABLE transacao (
    id_transacao INT AUTO_INCREMENT,

    id_empresa_origem INT NOT NULL,
    id_empresa_destino INT NOT NULL,
    id_usuario INT NOT NULL,

    tipo ENUM(
        'COMPRA_VENDA',
        'TRANSFERENCIA'
    ) NOT NULL,

    status ENUM(
        'PENDENTE',
        'CONCLUIDA',
        'CANCELADA'
    ) NOT NULL DEFAULT 'PENDENTE',

    data_transacao DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    descricao TEXT NULL,

    PRIMARY KEY (id_transacao),

    FOREIGN KEY (id_empresa_origem)
        REFERENCES empresa(id_empresa),

    FOREIGN KEY (id_empresa_destino)
        REFERENCES empresa(id_empresa),

    FOREIGN KEY (id_usuario)
        REFERENCES usuario(id_usuario),

    CHECK (id_empresa_origem <> id_empresa_destino)

) ENGINE = InnoDB;

-- item transacao (nos diz os creditos que estao sendo movimentados)

CREATE TABLE item_transacao (
    id_item_transacao INT AUTO_INCREMENT,

    id_transacao INT NOT NULL,
    id_credito INT NOT NULL,

    quantidade DECIMAL(15,4) NOT NULL,

    PRIMARY KEY (id_item_transacao),

    FOREIGN KEY (id_transacao)
        REFERENCES transacao(id_transacao),

    FOREIGN KEY (id_credito)
        REFERENCES credito(id_credito),

    UNIQUE (id_transacao, id_credito),

    CHECK (quantidade > 0)

) ENGINE = InnoDB;


-- auditoria 

CREATE TABLE auditoria_transacao (
    id_auditoria INT AUTO_INCREMENT,

    id_transacao INT NOT NULL,
    id_usuario INT NOT NULL,

    resultado ENUM(
        'PENDENTE',
        'APROVADA',
        'REPROVADA'
    ) NOT NULL DEFAULT 'PENDENTE',

    parecer TEXT NULL,

    data_auditoria DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id_auditoria),

    FOREIGN KEY (id_transacao)
        REFERENCES transacao(id_transacao),

    FOREIGN KEY (id_usuario)
        REFERENCES usuario(id_usuario)

) ENGINE = InnoDB;



-- mportante: a tabela, sozinha,
-- não cria uma blockchain nem impede alterações. 
-- A geração e a validação dos hashes, a sequência dos registros e as permissões de escrita precisarão ser implementadas no backend.

CREATE TABLE historico_ledger (            
    id_historico BIGINT AUTO_INCREMENT,
    id_transacao INT NOT NULL,

    hash_anterior CHAR(64) NULL,
    hash_atual CHAR(64) NOT NULL UNIQUE,

    dados_registro JSON NOT NULL,

    registrado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id_historico),

    FOREIGN KEY (id_transacao)
        REFERENCES transacao(id_transacao)

) ENGINE = InnoDB;



-- essa serve para os logs do usuario 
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

    FOREIGN KEY (id_usuario)
        REFERENCES usuario(id_usuario)

) ENGINE = InnoDB;



SHOW CREATE TABLE endereco;

SHOW CREATE TABLE telefone;

SHOW CREATE TABLE metodologia;

SHOW CREATE TABLE monitoramento;

SHOW CREATE TABLE registro_emissao;

ALTER TABLE registro_emissao
DROP CHECK registro_emissao_chk_1;

ALTER TABLE registro_emissao
ADD CONSTRAINT chk_registro_emissao_quantidade
CHECK (quantidade_tco2e > 0);

SHOW CREATE TABLE registro_emissao;

ALTER TABLE registro_emissao
DROP CHECK registro_emissao_chk_1;

SHOW CREATE TABLE evidencia;

ALTER TABLE monitoramento
ADD CONSTRAINT uk_monitoramento_projeto
UNIQUE (id_monitoramento, id_projeto);

ALTER TABLE evidencia
ADD CONSTRAINT fk_evidencia_monitoramento_projeto
FOREIGN KEY (id_monitoramento, id_projeto)
REFERENCES monitoramento (id_monitoramento, id_projeto);

SHOW CREATE TABLE evidencia;

SHOW CREATE TABLE credito;

ALTER TABLE evidencia
DROP FOREIGN KEY evidencia_ibfk_2;

ALTER TABLE credito
ADD CONSTRAINT fk_credito_monitoramento_projeto
FOREIGN KEY (id_monitoramento, id_projeto)
REFERENCES monitoramento (id_monitoramento, id_projeto);

ALTER TABLE credito
DROP FOREIGN KEY credito_ibfk_2;

SHOW CREATE TABLE credito;

SHOW CREATE TABLE carteira_credito;

SHOW CREATE TABLE transacao;

SHOW CREATE TABLE item_transacao;

SHOW CREATE TABLE auditoria_transacao;

SHOW CREATE TABLE historico_ledger;

SHOW CREATE TABLE log_auditoria;

SHOW CREATE TABLE perfil;

SHOW CREATE TABLE empresa;

SHOW CREATE TABLE usuario;

SHOW CREATE TABLE certificadora;

SHOW CREATE TABLE projeto;

SHOW CREATE TABLE projeto_metodologia;