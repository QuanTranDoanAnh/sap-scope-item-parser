import json
from io import BytesIO

import pandas as pd

from models.scope_item import ScopeItem


def scope_items_to_flat_rows(scope_items: list[ScopeItem]) -> list[dict]:
    rows = []

    for item in scope_items:
        rows.append(
            {
                "scope_item_id": item.scope_item_id,
                "title": item.title,
                "release_version": item.release_version,
                "country": item.country,
                "language": item.language,
                "document_count": len(item.documents),
                "purpose": item.purpose,
                "roles": "; ".join(item.roles),
                "master_data": "; ".join(item.master_data),
                "process_steps": "; ".join(item.process_steps),
                "apps": "; ".join(item.apps),
                "setup_activities": "; ".join(item.setup_activities),
                "dependencies": "; ".join(item.dependencies),
                "integration_signals": "; ".join(item.integration_signals),
                "accounting_impact": item.accounting_impact,
                "confidence": item.confidence,
            }
        )

    return rows


def scope_items_to_dataframe(scope_items: list[ScopeItem]) -> pd.DataFrame:
    return pd.DataFrame(scope_items_to_flat_rows(scope_items))


def scope_items_to_json_bytes(scope_items: list[ScopeItem]) -> bytes:
    payload = [item.model_dump(mode="json") for item in scope_items]

    return json.dumps(
        payload,
        ensure_ascii=False,
        indent=2,
    ).encode("utf-8")


def scope_items_to_excel_bytes(scope_items: list[ScopeItem]) -> bytes:
    output = BytesIO()

    flat_df = scope_items_to_dataframe(scope_items)

    documents_rows = []
    roles_rows = []
    master_data_rows = []
    process_steps_rows = []
    apps_rows = []
    setup_rows = []
    dependency_rows = []
    integration_rows = []

    for item in scope_items:
        for doc in item.documents:
            documents_rows.append(
                {
                    "scope_item_id": item.scope_item_id,
                    "file_name": doc.file_name,
                    "document_type": doc.document_type.value,
                    "file_extension": doc.file_extension,
                    "release_version": doc.release_version,
                    "country": doc.country,
                    "language": doc.language,
                    "text_length": doc.text_length,
                    "extraction_status": doc.extraction_status,
                    "extraction_error": doc.extraction_error,
                }
            )

        for role in item.roles:
            roles_rows.append({"scope_item_id": item.scope_item_id, "role": role})

        for master_data in item.master_data:
            master_data_rows.append(
                {"scope_item_id": item.scope_item_id, "master_data": master_data}
            )

        for step in item.process_steps:
            process_steps_rows.append(
                {"scope_item_id": item.scope_item_id, "process_step": step}
            )

        for app in item.apps:
            apps_rows.append({"scope_item_id": item.scope_item_id, "app": app})

        for setup_activity in item.setup_activities:
            setup_rows.append(
                {
                    "scope_item_id": item.scope_item_id,
                    "setup_activity": setup_activity,
                }
            )

        for dependency in item.dependencies:
            dependency_rows.append(
                {
                    "scope_item_id": item.scope_item_id,
                    "dependency": dependency,
                }
            )

        for signal in item.integration_signals:
            integration_rows.append(
                {
                    "scope_item_id": item.scope_item_id,
                    "integration_signal": signal,
                }
            )

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        flat_df.to_excel(writer, sheet_name="scope_items", index=False)
        pd.DataFrame(documents_rows).to_excel(
            writer, sheet_name="documents", index=False
        )
        pd.DataFrame(roles_rows).to_excel(writer, sheet_name="roles", index=False)
        pd.DataFrame(master_data_rows).to_excel(
            writer, sheet_name="master_data", index=False
        )
        pd.DataFrame(process_steps_rows).to_excel(
            writer, sheet_name="process_steps", index=False
        )
        pd.DataFrame(apps_rows).to_excel(writer, sheet_name="apps", index=False)
        pd.DataFrame(setup_rows).to_excel(
            writer, sheet_name="setup_activities", index=False
        )
        pd.DataFrame(dependency_rows).to_excel(
            writer, sheet_name="dependencies", index=False
        )
        pd.DataFrame(integration_rows).to_excel(
            writer, sheet_name="integration_signals", index=False
        )

    return output.getvalue()
