from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

JWT_SECRET_PADRAO = "troque-este-segredo-em-producao"
ADMIN_SENHA_PADRAO = "Admin@12345"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "CarbonTrace API"
    environment: str = "development"

    database_url: str = "mysql+pymysql://carbontrace:carbontrace@localhost:3306/carbontrace?charset=utf8mb4"

    jwt_secret: str = JWT_SECRET_PADRAO
    jwt_algorithm: str = "HS256"
    jwt_expiration_minutes: int = 60

    cors_origins: str = "http://localhost:5173,http://localhost:8080"

    admin_nome: str = "Administrador"
    admin_email: str = "admin@carbontrace.com"
    admin_senha: str = ADMIN_SENHA_PADRAO

    login_max_tentativas: int = 5
    login_janela_segundos: int = 300

    @model_validator(mode="after")
    def _exigir_segredos_fora_de_dev(self):
        if self.environment != "development":
            if self.jwt_secret == JWT_SECRET_PADRAO or len(self.jwt_secret) < 32:
                raise ValueError("Defina JWT_SECRET (mínimo 32 caracteres) fora do ambiente de desenvolvimento")
            if self.admin_senha == ADMIN_SENHA_PADRAO:
                raise ValueError("Defina ADMIN_SENHA fora do ambiente de desenvolvimento")
        return self

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
