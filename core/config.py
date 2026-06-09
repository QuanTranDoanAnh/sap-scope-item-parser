import os
import streamlit as st
from dataclasses import dataclass

from dotenv import load_dotenv


load_dotenv()


@dataclass
class AppConfig:
    supabase_url: str | None = st.secrets.get("supabase", {}).get(
        "service_role_key"
    ) or os.getenv("SUPABASE_URL")
    supabase_service_role_key: str | None = st.secrets.get("supabase", {}).get(
        "service_role_key"
    ) or os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    supabase_anon_key: str | None = st.secrets.get("supabase", {}).get(
        "anon_key"
    ) or os.getenv("SUPABASE_ANON_KEY")

    openai_api_key: str | None = st.secrets.get("openai", {}).get(
        "api_key"
    ) or os.getenv("OPENAI_API_KEY")
    embedding_model: str = st.secrets.get("openai", {}).get(
        "embedding_model"
    ) or os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
    embedding_dimension: int = int(
        st.secrets.get("openai", {}).get("embedding_dimension")
        or os.getenv("EMBEDDING_DIMENSION", "1536")
    )

    neo4j_uri: str | None = st.secrets.get("neo4j", {}).get("uri") or os.getenv(
        "NEO4J_URI"
    )
    neo4j_username: str | None = st.secrets.get("neo4j", {}).get(
        "username"
    ) or os.getenv("NEO4J_USERNAME")
    neo4j_password: str | None = st.secrets.get("neo4j", {}).get(
        "password"
    ) or os.getenv("NEO4J_PASSWORD")
    neo4j_database: str = st.secrets.get("neo4j", {}).get("database") or os.getenv(
        "NEO4J_DATABASE", "neo4j"
    )

    app_env: str = st.secrets.get("app", {}).get("env") or os.getenv("APP_ENV", "local")


config = AppConfig()
