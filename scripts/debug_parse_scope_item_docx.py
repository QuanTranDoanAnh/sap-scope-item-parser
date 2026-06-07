from services.scope_item_docx_table_parser import extract_scope_item_tables_from_docx


if __name__ == "__main__":
    path = "16R_S4CLD2602_BPD_EN_DE.docx"

    result = extract_scope_item_tables_from_docx(path)

    print("\nROLES")
    for x in result.roles:
        print("-", x)

    print("\nMASTER DATA")
    for x in result.master_data:
        print("-", x)

    print("\nDEPENDENCIES")
    for x in result.dependencies:
        print("-", x)

    print("\nPROCESS STEPS")
    for x in result.process_steps:
        print("-", x)

    print("\nAPPS")
    for x in result.apps:
        print("-", x)
