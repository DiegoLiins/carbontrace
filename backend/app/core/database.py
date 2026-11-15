import time
from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    pass


def criar_engine() -> Engine:
    s = get_settings()
    return create_engine(
        s.database_url,
        pool_size=s.db_pool_size,
        max_overflow=s.db_max_overflow,
        pool_timeout=s.db_pool_timeout,
        pool_recycle=s.db_pool_recycle,
        pool_pre_ping=True,
        connect_args={"connect_timeout": s.db_connect_timeout},
    )


engine = criar_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def verificar_conexao(eng: Engine | None = None) -> tuple[bool, float | None]:
    """Executa SELECT 1 e devolve (conectado, latência em ms)."""
    inicio = time.perf_counter()
    try:
        with (eng or engine).connect() as conn:
            conn.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return False, None
    return True, round((time.perf_counter() - inicio) * 1000, 1)


def estado_pool(eng: Engine | None = None) -> dict:
    pool = (eng or engine).pool
    return {
        "tamanho": pool.size(),
        "em_uso": pool.checkedout(),
        "livres": pool.checkedin(),
        "excedentes": max(0, pool.overflow()),
        "max_excedentes": get_settings().db_max_overflow,
    }
