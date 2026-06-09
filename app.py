import streamlit as st

from services.auth_service import (
    login_required,
    show_user_sidebar,
    has_global_role_at_least,
)

st.set_page_config(
    page_title="SAP Scope Item Parser",
    page_icon="🧭",
    layout="wide",
)

current_user = login_required()
show_user_sidebar()

pages = {
    "Workspace": [
        st.Page(
            "pages/01_🏢_Project_Workspace.py", title="Project Workspace", icon="🏢"
        ),
    ],
    "Consultant Workflow": [
        st.Page(
            "pages/02_📄_Requirement_Extraction.py",
            title="Requirement Extraction",
            icon="📄",
        ),
        st.Page(
            "pages/03_🎯_Requirement_to_Scope_Matching.py",
            title="Requirement Matching",
            icon="🎯",
        ),
        st.Page(
            "pages/04_🧑‍💼_Review_Workspace.py", title="Review Workspace", icon="🧑‍💼"
        ),
        st.Page(
            "pages/05_🧩_Requirement_Coverage_Analysis.py",
            title="Coverage Analysis",
            icon="🧩",
        ),
        st.Page(
            "pages/06_🧭_Fit_Gap_Assessment.py", title="Fit-Gap Assessment", icon="🧭"
        ),
        st.Page(
            "pages/07_📊_Estimation_Report.py", title="Estimation Report", icon="📊"
        ),
        st.Page(
            "pages/08_📄_DDA_Report_Generator.py",
            title="DDA Report Generator",
            icon="📄",
        ),
    ],
    "Reference": [
        st.Page(
            "pages/20_📚_Scope_Item_Library.py", title="Scope Item Library", icon="📚"
        ),
        st.Page(
            "pages/21_🕸️_Graph_Explorer.py", title="Graph Explorer", icon="🕸️"
        ),
    ],
    "Expert / Lab": [
        st.Page(
            "pages/70_🧭_Single_Prompt_GraphRAG_Matching.py", title="Single Prompt for GraphRAG Matching", icon="🧭"
        ),
        st.Page(
            "pages/71_🔎_Legacy_Requirement_Matching.py", title="Legacy Requirement Matching", icon="🔎"
        ),
        st.Page(
            "pages/72_🧮_Legacy_Estimation_Workspace.py", title="Legacy Estimation Workspace", icon="🧮"
        ),
    ],
}

if has_global_role_at_least("ADMIN"):
    pages["Knowledge Base"] = [ 
        st.Page(
            "pages/80_📦_Upload_Package.py", title="Upload SAP Package", icon="📦"
        ),
        st.Page(
            "pages/81_🧠_Vector_Index_Admin.py",
            title="Vector Index Admin",
            icon="🧠",
        ),
        st.Page("pages/82_🗄️_Supabase_Admin.py", title="Supabase Admin", icon="🗄️"),
        st.Page(
            "pages/83_🕸️_Neo4j_Graph_Admin.py",
            title="Neo4j Graph Admin",
            icon="🕸️",
        ),
        st.Page(
            "pages/84_✅_Extraction_Quality.py",
            title="Extraction Quality",
            icon="✅",
        ),
        st.Page(
            "pages/85_⬇️_Export_Knowledge_Base.py",
            title="Export Knowledge Base",
            icon="⬇️",
        ),
    ]
    

if has_global_role_at_least("ADMIN"):
    pages["Administration"] = [
        st.Page("pages/90_⚙️_Rule_Management.py", title="Rule Management", icon="⚙️"),
        st.Page(
            "pages/91_🎨_Report_Template_Management.py",
            title="Report Templates",
            icon="🎨",
        ),
        st.Page("pages/92_⏳_Background_Jobs.py", title="Background Jobs", icon="⏳"),
        st.Page("pages/93_👤_User_Management.py", title="User Management", icon="👤"),
    ]

pg = st.navigation(pages)
pg.run()
