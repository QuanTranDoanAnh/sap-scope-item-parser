from supabase import Client, create_client

from core.config import config


def get_supabase_client() -> Client:
    if not config.supabase_url:
        raise ValueError("SUPABASE_URL is missing.")

    if not config.supabase_service_role_key:
        raise ValueError("SUPABASE_SERVICE_ROLE_KEY is missing.")

    return create_client(
        config.supabase_url,
        config.supabase_service_role_key,
    )
