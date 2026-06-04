from pydantic import Field
from pydantic_settings import BaseSettings
from dotenv import load_dotenv


load_dotenv()


class AppConfig(BaseSettings):
    supabase_url: str | None = Field(default=None, alias="SUPABASE_URL")
    supabase_service_role_key: str | None = Field(
        default=None,
        alias="SUPABASE_SERVICE_ROLE_KEY",
    )
    supabase_anon_key: str | None = Field(default=None, alias="SUPABASE_ANON_KEY")
    app_env: str = Field(default="local", alias="APP_ENV")


config = AppConfig()
