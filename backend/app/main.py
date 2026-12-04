import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.exc import DBAPIError, OperationalError, SQLAlchemyError
from sqlalchemy.exc import TimeoutError as PoolTimeoutError

from app.auth.security import hash_senha
from app.config import get_settings
from app.core.database import SessionLocal
from app.core.logs import configurar_logs, registrar_requisicao
from app.core.monitoramento import monitor
from app.core.erros import ErroAplicacao, NaoAutenticado
from app.models import Perfil, Usuario, agora_utc
from app.repositories.usuarios import id_perfil
from app.routes import (
    auditoria,
    auth,
    creditos,
    organizacoes,
    projetos,
    relatorios,
    saude,
    simposio,
    transacoes,
    usuarios,
)

logger = logging.getLogger("carbontrace")


def criar_admin_inicial() -> None:
    s = get_settings()
    with SessionLocal() as db:
        id_admin = id_perfil(db, Perfil.ADMINISTRADOR.value)
        if db.execute(select(Usuario.id_usuario).where(Usuario.id_perfil == id_admin).limit(1)).first():
            return
        db.add(Usuario(id_perfil=id_admin, nome=s.admin_nome, cpf=s.admin_cpf, email=s.admin_email.lower(),
                       senha_hash=hash_senha(s.admin_senha), ativo=True, criado_em=agora_utc()))
        db.commit()
        logger.info("Administrador inicial criado: %s", s.admin_email)


@asynccontextmanager
async def lifespan(_: FastAPI):
    try:
        criar_admin_inicial()
    except SQLAlchemyError as exc:
        logger.warning("Não foi possível criar o administrador inicial: %s", exc)
    yield


settings = get_settings()
configurar_logs(settings.log_level, settings.formato_log)
app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="API do CarbonTrace — rastreabilidade e comercialização de créditos de carbono.",
    lifespan=lifespan,
    # Documentação interativa só fora de produção (não expõe o mapa da API publicamente).
    docs_url="/api/docs" if settings.app_env != "production" else None,
    redoc_url="/api/redoc" if settings.app_env != "production" else None,
    openapi_url="/api/openapi.json" if settings.app_env != "production" else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


app.middleware("http")(registrar_requisicao)


@app.middleware("http")
async def cabecalhos_seguranca(request: Request, call_next):
    resposta = await call_next(request)
    resposta.headers["X-Content-Type-Options"] = "nosniff"
    resposta.headers["X-Frame-Options"] = "DENY"
    resposta.headers["Referrer-Policy"] = "no-referrer"
    resposta.headers["Cache-Control"] = "no-store"
    return resposta


@app.exception_handler(ErroAplicacao)
async def erro_aplicacao(_: Request, exc: ErroAplicacao):
    cabecalhos = {"WWW-Authenticate": "Bearer"} if isinstance(exc, NaoAutenticado) else None
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.mensagem, "codigo": exc.codigo}, headers=cabecalhos)


@app.exception_handler(RequestValidationError)
async def erro_validacao(_: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={"detail": jsonable_encoder(exc.errors()), "codigo": "DADOS_INVALIDOS"})


# Códigos do cliente MySQL para falha de conexão (servidor fora do ar, conexão perdida, credencial recusada).
ERROS_CONEXAO_MYSQL = {1045, 2002, 2003, 2005, 2006, 2013, 2055}
# Usuário da aplicação sem privilégio para a operação (configuração do banco, não erro do cliente).
ERROS_PERMISSAO_MYSQL = {1044, 1142, 1143}


@app.exception_handler(DBAPIError)
async def erro_banco(_: Request, exc: DBAPIError):
    # Triggers de imutabilidade usam SQLSTATE 45000 (código MySQL 1644).
    codigo = getattr(exc.orig, "args", [None])[0]
    if codigo == 1644:
        return JSONResponse(status_code=409, content={"detail": str(exc.orig.args[1]), "codigo": "REGISTRO_IMUTAVEL"})
    if codigo == 3819:
        return JSONResponse(status_code=409, content={"detail": "Operação viola uma regra do banco (saldo ou valor inválido)", "codigo": "RESTRICAO_VIOLADA"})
    if codigo in ERROS_PERMISSAO_MYSQL:
        logger.error("Usuário do banco sem privilégio para a operação: %s", exc.orig)
        return JSONResponse(status_code=500, content={"detail": "Operação não permitida ao usuário da aplicação no banco", "codigo": "PERMISSAO_BANCO"})
    if exc.connection_invalidated or (isinstance(exc, OperationalError) and codigo in ERROS_CONEXAO_MYSQL):
        monitor.falha_banco(f"{codigo}: {exc.orig}")
        return JSONResponse(status_code=503, content={"detail": "Banco de dados indisponível. Tente novamente em instantes.", "codigo": "BANCO_INDISPONIVEL"})
    logger.exception("Erro de banco de dados")
    return JSONResponse(status_code=500, content={"detail": "Erro interno ao acessar o banco de dados", "codigo": "ERRO_BANCO"})


@app.exception_handler(Exception)
async def erro_inesperado(request: Request, _: Exception):
    """Erro não previsto: resposta JSON sem detalhes; o detalhe completo fica no log com o mesmo id."""
    id_req = getattr(request.state, "id_requisicao", None)
    return JSONResponse(status_code=500, content={"detail": "Erro interno. Informe o identificador ao suporte.",
                                                  "codigo": "ERRO_INTERNO", "id_requisicao": id_req},
                        headers={"X-Request-ID": id_req} if id_req else None)


@app.exception_handler(PoolTimeoutError)
async def pool_esgotado(_: Request, exc: PoolTimeoutError):
    logger.error("Pool de conexões esgotado: %s", exc)
    return JSONResponse(status_code=503, content={"detail": "Servidor ocupado. Tente novamente em instantes.", "codigo": "BANCO_OCUPADO"})


for r in (auth, usuarios, organizacoes, projetos, creditos, transacoes, auditoria, relatorios, simposio):
    app.include_router(r.router, prefix="/api")
app.include_router(saude.router)
