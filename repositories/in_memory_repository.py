import streamlit as st
from models.document import ParsedDocument
from models.scope_item import ScopeItem


DOCUMENTS_KEY = "parsed_documents"
SCOPE_ITEMS_KEY = "scope_items"


def init_repository() -> None:
    if DOCUMENTS_KEY not in st.session_state:
        st.session_state[DOCUMENTS_KEY] = []

    if SCOPE_ITEMS_KEY not in st.session_state:
        st.session_state[SCOPE_ITEMS_KEY] = []


def save_documents(documents: list[ParsedDocument]) -> None:
    st.session_state[DOCUMENTS_KEY] = documents


def get_documents() -> list[ParsedDocument]:
    return st.session_state.get(DOCUMENTS_KEY, [])


def save_scope_items(scope_items: list[ScopeItem]) -> None:
    st.session_state[SCOPE_ITEMS_KEY] = scope_items


def get_scope_items() -> list[ScopeItem]:
    return st.session_state.get(SCOPE_ITEMS_KEY, [])
