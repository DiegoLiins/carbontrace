"""Testes de integração executados contra um MySQL real (o mesmo schema de database/init.sql)."""

import os
import re
from pathlib import Path

import pymysql
import pytest
from sqlalchemy.engine import make_url

TEST_DB = os.environ.get("TEST_DATABASE_NAME", "carbontrace_test")
ADMIN_URL = os.environ.get("TEST_ADMIN_DATABASE_URL", "mysql+pymysql://root:root@localhost:3306/mysql")
_admin = make_url(ADMIN_URL)
# A API roda nos testes com um usuário sem privilégios administrativos (apenas SELECT, INSERT, UPDATE);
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

INIT_SQL = Path(__file__).resolve().parents[2] / "database" / "init.sql"
TABELAS = ["auditorias_hash", "registros_hash", "transacoes", "validacoes", "creditos", "projetos", "usuarios"]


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
        for comando in dividir_sql(INIT_SQL.read_text(encoding="utf-8")):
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


@pytest.fixture
def criar_usuario(client):
    contador = {"n": 0}

    def _criar(perfil: str, nome: str | None = None) -> dict:
        from app.auth.security import hash_senha
        from app.core.database import SessionLocal
        from app.models import Usuario

        contador["n"] += 1
        email = f"{perfil.lower()}{contador['n']}@teste.com"
        with SessionLocal() as db:
            u = Usuario(nome=nome or f"{perfil.title()} {contador['n']}", email=email,
                        senha_hash=hash_senha(SENHA), perfil=perfil, ativo=True)
            db.add(u)
            db.commit()
            uid = u.id
        r = client.post("/api/auth/login", json={"email": email, "senha": SENHA})
        assert r.status_code == 200, r.text
        token = r.json()["access_token"]
        return {"id": uid, "email": email, "token": token, "headers": {"Authorization": f"Bearer {token}"}}

    return _criar


@pytest.fixture
def cenario(client, criar_usuario):
    """Cria vendedor, comprador e auditor, um projeto e um crédito validado e ofertado."""
    vendedor = criar_usuario("VENDEDOR")
    comprador = criar_usuario("COMPRADOR")
    auditor = criar_usuario("AUDITOR")
    projeto = client.post("/api/projetos", headers=vendedor["headers"], json={
        "nome": "Reflorestamento Mata Atlântica", "tipo": "REFLORESTAMENTO",
        "localizacao": "Recife - PE", "metodologia": "VM0047", "area_hectares": "120.50",
    }).json()
    credito = client.post("/api/creditos", headers=vendedor["headers"], json={
        "projeto_id": projeto["id"], "ano_referencia": 2025, "toneladas_co2": "100.00",
    }).json()
    client.post(f"/api/creditos/{credito['id']}/validar", headers=auditor["headers"],
                json={"resultado": "APROVADO", "parecer": "Metodologia conferida"})
    client.post(f"/api/creditos/{credito['id']}/oferta", headers=vendedor["headers"], json={"preco_tonelada": "50.00"})
    return {"vendedor": vendedor, "comprador": comprador, "auditor": auditor, "projeto": projeto, "credito": credito}
