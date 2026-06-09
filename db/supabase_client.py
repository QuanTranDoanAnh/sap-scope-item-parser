import os
import streamlit as st
from supabase import create_client


def get_supabase_client():
    url = st.secrets.get("supabase", {}).get("url") or os.getenv("SUPABASE_URL")
    key = (
        st.secrets.get("supabase", {}).get("service_role_key")
        or os.getenv("SUPABASE_SERVICE_ROLE_KEY")
        or st.secrets.get("supabase", {}).get("anon_key")
        or os.getenv("SUPABASE_ANON_KEY")
    )

    if not url or not key:
        raise RuntimeError("Supabase URL/key is missing.")

    return create_client(url, key)
