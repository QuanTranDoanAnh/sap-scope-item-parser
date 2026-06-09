import pandas as pd
import streamlit as st

from repositories.in_memory_repository import init_repository, get_scope_items
from graph.neo4j_client import verify_neo4j_connection
from graph.graph_schema import initialize_graph_schema
from graph.graph_writer import Neo4jGraphWriter
from services.auth_service import login_required, require_global_role, show_user_sidebar


st.set_page_config(
    page_title="Neo4j Graph Admin",
    page_icon="🕸️",
    layout="wide",
)

init_repository()

if "current_user" not in st.session_state:
    current_user = login_required()
else:
    current_user = st.session_state["current_user"]

# show_user_sidebar()
require_global_role("ADMIN")

st.title("🕸️ Neo4j Graph Admin")

scope_items = get_scope_items()

st.subheader("Local Knowledge Base")

col1, col2, col3, col4 = st.columns(4)

col1.metric("Scope Items", len(scope_items))
col2.metric("Roles", sum(len(item.roles) for item in scope_items))
col3.metric("Process Steps", sum(len(item.process_steps) for item in scope_items))
col4.metric("Apps", sum(len(item.apps) for item in scope_items))

st.divider()

st.subheader("Neo4j Connection")

if st.button("Test Neo4j Connection"):
    try:
        ok = verify_neo4j_connection()
        if ok:
            st.success("Neo4j connection successful.")
        else:
            st.error("Neo4j connection failed.")
    except Exception as exc:
        st.error("Neo4j connection failed.")
        st.exception(exc)

st.divider()

st.subheader("Initialize Graph Schema")

if st.button("Create Neo4j Constraints and Indexes"):
    try:
        result = initialize_graph_schema()
        st.success("Neo4j schema initialized.")
        st.json(result)
    except Exception as exc:
        st.error("Failed to initialize Neo4j schema.")
        st.exception(exc)

st.divider()

st.subheader("Write Scope Item Knowledge Graph")

batch_size = st.slider(
    "Neo4j write batch size",
    min_value=10,
    max_value=500,
    value=100,
    step=10,
)

clear_before_write = st.checkbox(
    "Clear existing Neo4j graph before writing",
    value=False,
    help="Use only during MVP testing. This deletes all nodes and relationships in the Neo4j database.",
)

if not scope_items:
    st.warning("No local Scope Items found. Please upload and parse a package first.")
else:
    if st.button("Write Knowledge Graph to Neo4j", type="primary"):
        writer = None

        try:
            writer = Neo4jGraphWriter()

            with st.spinner("Writing graph to Neo4j..."):
                if clear_before_write:
                    writer.clear_graph()

                result = writer.write_scope_items(
                    scope_items=scope_items,
                    batch_size=batch_size,
                )

            st.success(result["message"])
            st.json(result)

        except Exception as exc:
            st.error("Failed to write graph to Neo4j.")
            st.exception(exc)

        finally:
            if writer:
                writer.close()

st.divider()

st.subheader("Graph Summary")

if st.button("Refresh Graph Summary"):
    writer = None

    try:
        writer = Neo4jGraphWriter()
        summary = writer.get_graph_summary()

        tab_nodes, tab_relationships = st.tabs(["Nodes", "Relationships"])

        with tab_nodes:
            node_df = pd.DataFrame(summary["nodes"])
            st.dataframe(node_df, use_container_width=True, hide_index=True)

        with tab_relationships:
            rel_df = pd.DataFrame(summary["relationships"])
            st.dataframe(rel_df, use_container_width=True, hide_index=True)

    except Exception as exc:
        st.error("Failed to load graph summary.")
        st.exception(exc)

    finally:
        if writer:
            writer.close()

st.divider()

st.subheader("Scope Item Neighborhood")

scope_item_code = st.text_input(
    "Scope Item Code",
    value="1MX",
)

if st.button("Show Scope Item Neighborhood"):
    writer = None

    try:
        writer = Neo4jGraphWriter()
        rows = writer.find_scope_item_neighborhood(scope_item_code)

        if rows:
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        else:
            st.info("No graph neighborhood found for this Scope Item.")

    except Exception as exc:
        st.error("Failed to query Scope Item neighborhood.")
        st.exception(exc)

    finally:
        if writer:
            writer.close()
