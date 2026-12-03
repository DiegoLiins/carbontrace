"""Testes de integração contra um MySQL real com o schema oficial (01_schema_consolidado.sql + 02_ajustes_aplicacao.sql)."""

import os
import re
from pathlib import Path

import pymysql
import pytest
from sqlalchemy.engine import make_url

TEST_DB = os.environ.get("TEST_DATABASE_NAME", "carbontrace_test")
ADMIN_URL = os.environ.get("TEST_ADMIN_DATABASE_URL", "mysql+pymysql://root:root@localhost:3306/mysql")
_admin = make_url(ADMIN_URL)
# A API roda nos testes com o mesmo privilégio mínimo de produção (SELECT, INSERT, UPDATE e DELETE só em projeto_metodologia);
# o usuário administrativo é usado somente para criar/destruir o banco de testes e simular adulterações.
APP_USER, APP_SENHA = "ct_app_test", "ct_app_test"
os.environ.update({
    "APP_ENV": "development",
    "DATABASE_HOST": _admin.host or "localhost",
    "DATABASE_PORT": str(_admin.port or 3306),
    "DATABASE_NAME": TEST_DB,
    "DATABASE_USER": APP_USER,
    "DATABASE_PASSWORD": APP_SENHA,
})
os.environ["SECRET_KEY"] = "segredo-de-testes-com-no-minimo-32-caracteres"
os.environ.setdefault("LOGIN_MAX_TENTATIVAS", "5")
os.environ.setdefault("LOGIN_AVALIADOR", "true")

OFICIAL = Path(__file__).resolve().parents[2] / "database" / "oficial"
SCRIPTS = [OFICIAL / "01_schema_consolidado.sql", OFICIAL / "02_ajustes_aplicacao.sql"]
TABELAS = [
    "log_auditoria", "historico_ledger", "auditoria_transacao", "item_transacao", "transacao", "oferta",
    "carteira_credito", "credito", "evidencia", "registro_emissao", "monitoramento", "projeto_metodologia",
    "projeto", "metodologia", "telefone", "endereco", "usuario", "certificadora", "empresa",
]


def dividir_sql(script: str) -> list[str]:
    """Divide um script SQL respeitando instruções DELIMITER (usadas nos triggers)."""
    comandos, delimitador, atual = [], ";", []
    for linha in script.splitlines():
        if linha.strip().upper().startswith("DELIMITER"):
            delimitador = linha.split()[1]
            continue
        if linha.strip().startswith("--") and not atual:
            continue
        atual.append(linha)
        if linha.rstrip().endswith(delimitador):
            comando = "\n".join(atual).rstrip()
            comandos.append(comando[: -len(delimitador)])
            atual = []
    return [c for c in comandos if c.strip()]


def conectar(database: str | None = None):
    return pymysql.connect(
        host=_admin.host or "localhost", port=_admin.port or 3306, user=_admin.username,
        password=_admin.password or "", database=database, autocommit=True, charset="utf8mb4",
    )


def aplicar_schema() -> None:
    with conectar(TEST_DB) as conn, conn.cursor() as cur:
        for script in SCRIPTS:
            for comando in dividir_sql(script.read_text(encoding="utf-8")):
                cur.execute(comando)


@pytest.fixture(scope="session", autouse=True)
def banco_de_testes():
    if not re.fullmatch(r"[A-Za-z0-9_]+", TEST_DB):
        raise ValueError("Nome de banco de testes inválido")
    with conectar() as conn, conn.cursor() as cur:
        cur.execute(f"DROP DATABASE IF EXISTS `{TEST_DB}`")
        cur.execute(f"CREATE DATABASE `{TEST_DB}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        cur.execute(f"CREATE USER IF NOT EXISTS '{APP_USER}'@'%' IDENTIFIED BY '{APP_SENHA}'")
        cur.execute(f"GRANT SELECT, INSERT, UPDATE ON `{TEST_DB}`.* TO '{APP_USER}'@'%'")
    aplicar_schema()
    with conectar() as conn, conn.cursor() as cur:
        cur.execute(f"GRANT DELETE ON `{TEST_DB}`.`projeto_metodologia` TO '{APP_USER}'@'%'")
    yield


@pytest.fixture(autouse=True)
def limpar_banco():
    # TRUNCATE não dispara triggers de DELETE, permitindo limpar tabelas protegidas entre testes.
    with conectar(TEST_DB) as conn, conn.cursor() as cur:
        cur.execute("SET FOREIGN_KEY_CHECKS=0")
        for t in TABELAS:
            cur.execute(f"TRUNCATE TABLE {t}")
        cur.execute("SET FOREIGN_KEY_CHECKS=1")
    from app.routes.auth import limpar_tentativas

    limpar_tentativas()
    from app.services.avaliadores import limpar_limites

    limpar_limites()
    yield


@pytest.fixture
def sql():
    with conectar(TEST_DB) as conn:
        yield conn


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as c:
        yield c


SENHA = "Senha@123"


def executar(comando: str, *args):
    with conectar(TEST_DB) as conn, conn.cursor() as cur:
        cur.execute(comando, args)
        return cur.lastrowid


@pytest.fixture
def fabrica(client):
    """Cria registros direto no banco (como o administrador faria) e faz login dos usuários."""
    n = {"v": 0}

    def proximo() -> int:
        n["v"] += 1
        return n["v"]

    def empresa(status: str = "ATIVA") -> int:
        i = proximo()
        return executar("INSERT INTO empresa (razao_social, cnpj, data_cadastro, status) VALUES (%s, %s, NOW(), %s)",
                        f"[FICTÍCIO] Empresa {i}", f"{i:014d}", status)

    def certificadora() -> int:
        i = proximo()
        return executar("INSERT INTO certificadora (nome, cnpj, licenca, pais, data_cadastro, status) "
                        "VALUES (%s, %s, %s, 'Brasil', NOW(), 'ATIVA')", f"[FICTÍCIO] Certificadora {i}",
                        f"9{i:013d}", f"LIC-{i}")

    def metodologia() -> int:
        i = proximo()
        return executar("INSERT INTO metodologia (nome, versao, ativo) VALUES (%s, '1.0', 1)", f"VM{i:04d}")

    def usuario(perfil: str, id_empresa: int | None = None, id_certificadora: int | None = None) -> dict:
        i = proximo()
        if perfil in ("VENDEDOR", "COMPRADOR") and id_empresa is None:
            id_empresa = empresa()
        if perfil == "CERTIFICADORA" and id_certificadora is None:
            id_certificadora = certificadora()
        from app.auth.security import hash_senha

        email = f"{perfil.lower()}{i}@teste.com"
        uid = executar(
            "INSERT INTO usuario (id_perfil, id_empresa, id_certificadora, nome, cpf, email, senha_hash, ativo, criado_em) "
            "SELECT id_perfil, %s, %s, %s, %s, %s, %s, 1, NOW() FROM perfil WHERE nome = %s",
            id_empresa, id_certificadora, f"{perfil.title()} {i}", f"{i:011d}", email, hash_senha(SENHA), perfil)
        r = client.post("/api/auth/login", json={"email": email, "senha": SENHA})
        assert r.status_code == 200, r.text
        token = r.json()["access_token"]
        return {"id": uid, "email": email, "id_empresa": id_empresa, "id_certificadora": id_certificadora,
                "headers": {"Authorization": f"Bearer {token}"}}

    class F:
        pass

    f = F()
    f.empresa, f.certificadora, f.metodologia, f.usuario = empresa, certificadora, metodologia, usuario
    return f


def projeto_aprovado(client, vendedor: dict, certificadora: dict, id_metodologia: int, creditos: str = "100",
                     validar: dict | None = None) -> tuple[dict, dict]:
    """Fluxo RF02/RF03: cadastro → envio → aprovação pela certificadora → validação do crédito pelo auditor."""
    p = client.post("/api/projetos", headers=vendedor["headers"], json={
        "nome": "Reflorestamento Mata Atlântica", "tipo": "REFLORESTAMENTO", "localizacao": "Recife - PE",
        "area_hectares": "120.50", "id_certificadora": certificadora["id_certificadora"], "metodologias": [id_metodologia],
    })
    assert p.status_code == 201, p.text
    pid = p.json()["id_projeto"]
    assert client.post(f"/api/projetos/{pid}/enviar", headers=vendedor["headers"]).status_code == 200
    r = client.post(f"/api/projetos/{pid}/certificacao", headers=certificadora["headers"],
                    json={"aprovado": True, "parecer": "Conforme", "quantidade_creditos": creditos})
    assert r.status_code == 200, r.text
    credito = client.get(f"/api/creditos?id_projeto={pid}", headers=vendedor["headers"]).json()[0]
    if validar:
        v = client.post(f"/api/creditos/{credito['id_credito']}/validacao", headers=validar["headers"],
                        json={"aprovado": True, "justificativa": "Evidências e medições conferidas"})
        assert v.status_code == 200, v.text
        credito = v.json()
    return r.json(), credito


@pytest.fixture
def cenario(client, fabrica):
    """Vendedor com 100 tCO₂e em carteira, anúncio de 60 a R$ 50,00, comprador e auditor."""
    vendedor = fabrica.usuario("VENDEDOR")
    comprador = fabrica.usuario("COMPRADOR")
    auditor = fabrica.usuario("AUDITOR")
    cert = fabrica.usuario("CERTIFICADORA")
    projeto, credito = projeto_aprovado(client, vendedor, cert, fabrica.metodologia(), validar=auditor)
    oferta = client.post("/api/ofertas", headers=vendedor["headers"],
                         json={"id_credito": credito["id_credito"], "quantidade": "60", "preco_tco2e": "50.00"})
    assert oferta.status_code == 201, oferta.text
    return {"vendedor": vendedor, "comprador": comprador, "auditor": auditor, "certificadora": cert,
            "projeto": projeto, "credito": credito, "oferta": oferta.json()}


def comprar(client, cenario, quantidade="10", comprador=None):
    return client.post("/api/transacoes/compras", headers=(comprador or cenario["comprador"])["headers"], json={
        "id_oferta": cenario["oferta"]["id_oferta"], "quantidade": quantidade, "preco_esperado": "50.00"})


def auditar(client, cenario, id_transacao, resultado="APROVADA"):
    return client.post(f"/api/transacoes/{id_transacao}/auditoria", headers=cenario["auditor"]["headers"],
                       json={"resultado": resultado, "parecer": "Documentação conferida"})
