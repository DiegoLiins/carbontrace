import logging
import secrets
from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

ADMIN_SENHA_PADRAO = "Admin@12345"
# Mesmo padrão do MySQL local do docker-compose.yml (apenas desenvolvimento).
DATABASE_PASSWORD_PADRAO = "carbontrace"

logger = logging.getLogger("carbontrace")


class Settings(BaseSettings):
    """Configuração lida de variáveis de ambiente ou do arquivo `.env` (raiz do projeto ou `backend/`)."""

    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"), env_file_encoding="utf-8", env_ignore_empty=True, extra="ignore"
    )

    app_name: str = "CarbonTrace API"
    app_env: str = "development"
    secret_key: str = ""

    database_host: str = "localhost"
    database_port: int = 3306
    database_name: str = "carbontrace"
    database_user: str = "carbontrace"
    database_password: str = DATABASE_PASSWORD_PADRAO
    # Certificado da autoridade do MySQL (conteúdo PEM ou caminho do arquivo). Preenchido = conexão TLS verificada.
    database_ssl_ca: str = ""

    # Pool de conexões (SQLAlchemy QueuePool)
    db_pool_size: int = 5
    db_max_overflow: int = 10
    db_pool_timeout: int = 30
    db_pool_recycle: int = 1800
    db_connect_timeout: int = 10

    log_level: str = "INFO"
    # "texto" (legível) ou "json" (estruturado); vazio = json em produção, texto nos demais ambientes.
    log_format: str = ""

    jwt_algorithm: str = "HS256"
    jwt_expiration_minutes: int = 60

    cors_origins: str = "http://localhost:5173,http://localhost:8080"

    admin_nome: str = "Administrador"
    admin_email: str = "admin@carbontrace.com"
    admin_senha: str = ADMIN_SENHA_PADRAO
    admin_cpf: str = "00000000191"

    login_max_tentativas: int = 5
    login_janela_segundos: int = 300

    # Acesso de avaliador (simpósio): qualquer e-mail e senha criam um Comprador na empresa compradora fictícia.
    login_avaliador: bool = False
    avaliador_max_por_ip: int = 60
    avaliador_janela_segundos: int = 600
    avaliador_cnpj_empresa: str = "11222333000181"
    avaliador_dominio: str = "carbontrace.com.br"
    avaliador_razao_social: str = "[FICTÍCIO] Empresa Avaliadora do Simpósio Ltda."

    @model_validator(mode="after")
    def _validar_ambiente(self):
        if self.database_user.lower() == "root":
            raise ValueError("A aplicação não pode conectar ao MySQL com o usuário root")
        if self.app_env == "development":
            if not self.secret_key:
                self.secret_key = secrets.token_hex(32)
                logger.warning("SECRET_KEY não definida: usando chave temporária (tokens expiram ao reiniciar).")
        else:
            if len(self.secret_key) < 32:
                raise ValueError("Defina SECRET_KEY (mínimo 32 caracteres) fora do ambiente de desenvolvimento")
            if self.database_password == DATABASE_PASSWORD_PADRAO:
                raise ValueError("Defina DATABASE_PASSWORD fora do ambiente de desenvolvimento")
            if self.admin_senha == ADMIN_SENHA_PADRAO:
                raise ValueError("Defina ADMIN_SENHA fora do ambiente de desenvolvimento")
            from app.schemas.base import validar_forca_senha

            validar_forca_senha(self.admin_senha)
        return self

    @property
    def database_url(self) -> URL:
        return URL.create(
            "mysql+pymysql",
            username=self.database_user,
            password=self.database_password,
            host=self.database_host,
            port=self.database_port,
            database=self.database_name,
            query={"charset": "utf8mb4"},
        )

    @property
    def formato_log(self) -> str:
        return self.log_format or ("json" if self.app_env == "production" else "texto")

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
