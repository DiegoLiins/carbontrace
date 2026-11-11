from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "CarbonTrace API"
    environment: str = "development"

    database_url: str = "mysql+pymysql://carbontrace:carbontrace@localhost:3306/carbontrace?charset=utf8mb4"

    jwt_secret: str = "troque-este-segredo-em-producao"
    jwt_algorithm: str = "HS256"
    jwt_expiration_minutes: int = 60

    cors_origins: str = "http://localhost:5173,http://localhost:8080"

    admin_nome: str = "Administrador"
    admin_email: str = "admin@carbontrace.com"
    admin_senha: str = "Admin@12345"

    login_max_tentativas: int = 5
    login_janela_segundos: int = 300

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
