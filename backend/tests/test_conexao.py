"""Conexão FastAPI ↔ MySQL: saúde, diagnóstico, pool, logs e tratamento de falhas."""

import logging

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker

from app.config import get_settings
from app.core import database
from app.core.database import get_db
from app.main import app
from app.services.saude import TRIGGERS_ESPERADOS, analisar_privilegios
from tests.conftest import TEST_DB, conectar
from tests.test_auth_seguranca import _registro


def _engine(usuario: str | None = None, senha: str | None = None, porta: int | None = None):
    s = get_settings()
    return create_engine(URL.create("mysql+pymysql", username=usuario or s.database_user,
                                    password=senha or s.database_password, host=s.database_host,
                                    port=porta or s.database_port, database=s.database_name),
                         connect_args={"connect_timeout": 2})


@pytest.fixture
def usar_engine():
    """Faz a API usar outra conexão (simula banco fora do ar, senha errada ou usuário sem privilégio)."""
    engines = []

    def aplicar(eng):
        engines.append(eng)
        fabrica_sessao = sessionmaker(bind=eng, autoflush=False, expire_on_commit=False)

        def sessao():
            db = fabrica_sessao()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = sessao

    yield aplicar
    app.dependency_overrides.clear()
    for eng in engines:
        eng.dispose()


def test_health_publico(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["status"] == "ok" and corpo["banco"] == "ok" and corpo["latencia_ms"] >= 0


def test_diagnostico_somente_administrador(client, fabrica):
    assert client.get("/api/health/banco").status_code == 401
    vendedor = fabrica.usuario("VENDEDOR")
    assert client.get("/api/health/banco", headers=vendedor["headers"]).status_code == 403


def test_diagnostico_confirma_schema_triggers_e_privilegios(client, fabrica):
    admin = fabrica.usuario("ADMINISTRADOR")
    r = client.get("/api/health/banco", headers=admin["headers"])
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["status"] == "ok", d
    assert d["banco"] == TEST_DB and d["usuario"].startswith("ct_app_test@")
    assert d["tabelas_faltando"] == [] and d["triggers_faltando"] == []
    assert d["triggers_verificados"] is False  # usuário mínimo não tem o privilégio TRIGGER
    assert d["privilegios_faltando"] == [] and d["alertas"] == []
    assert d["pool"]["tamanho"] == get_settings().db_pool_size
    assert len(TRIGGERS_ESPERADOS) == 10


def test_diagnostico_aponta_tabela_ausente(client, fabrica, monkeypatch):
    admin = fabrica.usuario("ADMINISTRADOR")
    from app.core.database import Base
    from sqlalchemy import Column, Integer, Table

    tabela = Table("tabela_inexistente", Base.metadata, Column("id", Integer, primary_key=True))
    try:
        d = client.get("/api/health/banco", headers=admin["headers"]).json()
    finally:
        Base.metadata.remove(tabela)
    assert d["status"] == "atencao" and d["tabelas_faltando"] == ["tabela_inexistente"]


def test_analise_de_privilegios():
    b = "carbontrace"
    minimo = ["GRANT USAGE ON *.* TO `app`@`%`", f"GRANT SELECT, INSERT, UPDATE ON `{b}`.* TO `app`@`%`",
              f"GRANT DELETE ON `{b}`.`projeto_metodologia` TO `app`@`%`"]
    assert analisar_privilegios(minimo, b) == {"privilegios_faltando": [], "alertas": [], "_pode_ver_triggers": False}
    tudo = analisar_privilegios([f"GRANT ALL PRIVILEGES ON `{b}`.* TO `app`@`%`"], b)
    assert tudo["alertas"] and tudo["privilegios_faltando"] == []
    apagar = analisar_privilegios([f"GRANT SELECT, INSERT, UPDATE, DELETE ON `{b}`.* TO `app`@`%`"], b)
    assert "DELETE" in apagar["alertas"][0]
    assert "DROP" in analisar_privilegios(["GRANT DROP ON *.* TO `app`@`%`"], b)["alertas"][0]
    assert analisar_privilegios([f"GRANT SELECT ON `{b}`.* TO `app`@`%`"], b)["privilegios_faltando"] == [
        "INSERT", "UPDATE", "DELETE em projeto_metodologia"]
    assert analisar_privilegios(minimo[:2], b)["privilegios_faltando"] == ["DELETE em projeto_metodologia"]


def test_consultas_pela_sessao_da_api():
    with database.SessionLocal() as db:
        assert db.execute(text("SELECT COUNT(*) FROM perfil")).scalar() == 5
        assert db.execute(text("SELECT CURRENT_USER()")).scalar().startswith("ct_app_test@")


def test_usuario_da_aplicacao_nao_apaga_historico():
    with database.SessionLocal() as db:
        with pytest.raises(Exception) as erro:
            db.execute(text("DELETE FROM historico_ledger"))
        assert erro.value.orig.args[0] == 1142  # sem privilégio DELETE


def test_banco_fora_do_ar_retorna_503(client, usar_engine, monkeypatch):
    fora = _engine(porta=1)
    usar_engine(fora)
    r = client.post("/api/auth/login", json={"email": "x@teste.com", "senha": "Senha@123"})
    assert r.status_code == 503 and r.json()["codigo"] == "BANCO_INDISPONIVEL"
    monkeypatch.setattr(database, "engine", fora)
    assert client.get("/api/health").json() == {"status": "degradado", "banco": "indisponivel", "latencia_ms": None}


def test_senha_do_banco_errada_retorna_503(client, usar_engine):
    usar_engine(_engine(senha="senha-errada"))
    r = client.post("/api/auth/login", json={"email": "x@teste.com", "senha": "Senha@123"})
    assert r.status_code == 503 and r.json()["codigo"] == "BANCO_INDISPONIVEL"


def test_usuario_sem_privilegio_de_escrita(client, usar_engine):
    with conectar() as conn, conn.cursor() as cur:
        cur.execute("CREATE USER IF NOT EXISTS 'ct_leitura_test'@'%' IDENTIFIED BY 'ct_leitura_test'")
        cur.execute(f"GRANT SELECT ON `{TEST_DB}`.* TO 'ct_leitura_test'@'%'")
    try:
        usar_engine(_engine("ct_leitura_test", "ct_leitura_test"))
        r = client.post("/api/auth/registrar", json=_registro())
        assert r.status_code == 500 and r.json()["codigo"] == "PERMISSAO_BANCO"
    finally:
        with conectar() as conn, conn.cursor() as cur:
            cur.execute("DROP USER IF EXISTS 'ct_leitura_test'@'%'")


def test_remover_metodologia_do_projeto(client, fabrica):
    vendedor, cert = fabrica.usuario("VENDEDOR"), fabrica.usuario("CERTIFICADORA")
    m1, m2 = fabrica.metodologia(), fabrica.metodologia()
    p = client.post("/api/projetos", headers=vendedor["headers"], json={
        "nome": "Projeto M", "id_certificadora": cert["id_certificadora"], "metodologias": [m1, m2]}).json()
    r = client.patch(f"/api/projetos/{p['id_projeto']}", headers=vendedor["headers"], json={"metodologias": [m2]})
    assert r.status_code == 200, r.text
    with conectar(TEST_DB) as conn, conn.cursor() as cur:
        cur.execute("SELECT id_metodologia FROM projeto_metodologia WHERE id_projeto = %s", (p["id_projeto"],))
        assert [x[0] for x in cur.fetchall()] == [m2]


def test_log_de_requisicao_sem_dados_sensiveis(client, caplog):
    logger = logging.getLogger("carbontrace")
    logger.addHandler(caplog.handler)
    try:
        with caplog.at_level(logging.INFO, logger="carbontrace"):
            r = client.get("/api/creditos?busca=secreto", headers={"Authorization": "Bearer token-sigiloso",
                                                                    "X-Request-ID": "req-123"})
    finally:
        logger.removeHandler(caplog.handler)
    assert r.status_code == 401 and r.headers["X-Request-ID"] == "req-123"
    assert "id=req-123 GET /api/creditos 401" in caplog.text
    assert "token-sigiloso" not in caplog.text and "secreto" not in caplog.text
