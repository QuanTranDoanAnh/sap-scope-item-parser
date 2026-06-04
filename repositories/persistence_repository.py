from models.scope_item import ScopeItem
from repositories.local_json_repository import save_scope_items_to_json
from repositories.supabase_repository import SupabaseRepository


def save_knowledge_base(
    scope_items: list[ScopeItem],
    save_local: bool = True,
    save_supabase: bool = False,
    package_name: str = "streamlit_import",
    source_file_name: str | None = None,
) -> dict:
    result = {
        "local_saved": False,
        "supabase_saved": False,
        "supabase_package_id": None,
        "errors": [],
    }

    if save_local:
        try:
            save_scope_items_to_json(scope_items)
            result["local_saved"] = True
        except Exception as exc:
            result["errors"].append(f"Local save failed: {exc}")

    if save_supabase:
        try:
            repo = SupabaseRepository()
            package_id = repo.save_scope_item_knowledge_base(
                scope_items=scope_items,
                package_name=package_name,
                source_file_name=source_file_name,
            )
            result["supabase_saved"] = True
            result["supabase_package_id"] = package_id
        except Exception as exc:
            result["errors"].append(f"Supabase save failed: {exc}")

    return result
