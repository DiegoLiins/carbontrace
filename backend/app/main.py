import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError, OperationalError, SQLAlchemyError

from app.auth.security import hash_senha
from app.config import get_settings
from app.core.database import SessionLocal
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
app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="API do CarbonTrace — rastreabilidade e comercialização de créditos de carbono.",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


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


# Códigos do cliente MySQL para falha de conexão (servidor fora do ar, conexão perdida).
ERROS_CONEXAO_MYSQL = {2002, 2003, 2005, 2006, 2013, 2055}


@app.exception_handler(DBAPIError)
async def erro_banco(_: Request, exc: DBAPIError):
    # Triggers de imutabilidade usam SQLSTATE 45000 (código MySQL 1644).
    codigo = getattr(exc.orig, "args", [None])[0]
    if codigo == 1644:
        return JSONResponse(status_code=409, content={"detail": str(exc.orig.args[1]), "codigo": "REGISTRO_IMUTAVEL"})
    if codigo == 3819:
        return JSONResponse(status_code=409, content={"detail": "Operação viola uma regra do banco (saldo ou valor inválido)", "codigo": "RESTRICAO_VIOLADA"})
    if exc.connection_invalidated or (isinstance(exc, OperationalError) and codigo in ERROS_CONEXAO_MYSQL):
        logger.error("Banco de dados indisponível: %s", exc.orig)
        return JSONResponse(status_code=503, content={"detail": "Banco de dados indisponível. Tente novamente em instantes.", "codigo": "BANCO_INDISPONIVEL"})
    logger.exception("Erro de banco de dados")
    return JSONResponse(status_code=500, content={"detail": "Erro interno ao acessar o banco de dados", "codigo": "ERRO_BANCO"})


for r in (auth, usuarios, organizacoes, projetos, creditos, transacoes, auditoria, relatorios):
    app.include_router(r.router, prefix="/api")


@app.get("/health", tags=["Infra"])
@app.get("/api/health", tags=["Infra"])
def health():
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
        banco = "ok"
    except SQLAlchemyError:
        banco = "indisponivel"
    return {"status": "ok" if banco == "ok" else "degradado", "banco": banco}
