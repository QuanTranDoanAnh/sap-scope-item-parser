import pandas as pd
import streamlit as st

from services.graphrag_service import GraphRAGService
from config.sap_business_intents import (
    detect_business_intents,
    collect_lexical_terms,
    collect_title_terms,
    debug_intent_scores,
)


st.set_page_config(
    page_title="GraphRAG Matching",
    page_icon="🧭",
    layout="wide",
)

st.title("🧭 GraphRAG Requirement Matching")

st.markdown(
    """
    This page combines:
    - Supabase pgvector semantic search
    - Neo4j graph expansion
    - Optional LLM explanation
    """
)

requirement_text = st.text_area(
    "Customer requirement / RFP text / workshop note",
    height=220,
    placeholder=(
        "Example: We need intercompany sales where one company sells to the customer, "
        "another company ships the goods, and the system creates customer invoice, "
        "intercompany invoice, and AP accounting document automatically."
    ),
)

with st.expander("Debug: detected SAP business intents"):
    if requirement_text.strip():
        detected = detect_business_intents(requirement_text)
        st.write("Detected intents:", [rule.intent for rule in detected])
        st.write("Lexical terms:", collect_lexical_terms(requirement_text))
        st.write("Title terms:", collect_title_terms(requirement_text))
        st.dataframe(
            pd.DataFrame(debug_intent_scores(requirement_text)),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("Enter requirement text to see detected intents.")

col1, col2, col3 = st.columns(3)

with col1:
    semantic_match_count = st.slider(
        "Semantic chunks to retrieve",
        min_value=10,
        max_value=100,
        value=30,
        step=10,
    )

with col2:
    top_scope_items = st.slider(
        "Top scope items to analyze with graph",
        min_value=3,
        max_value=20,
        value=10,
        step=1,
    )

with col3:
    generate_explanations = st.checkbox(
        "Generate LLM explanations",
        value=False,
        help="Turn on after the ranking looks correct. This calls OpenAI chat completion.",
    )

if st.button("Run GraphRAG Matching", type="primary"):
    if not requirement_text.strip():
        st.error("Please enter requirement text.")
        st.stop()

    service = None

    try:
        service = GraphRAGService()

        with st.spinner("Running semantic search + graph expansion..."):
            result = service.match_requirements(
                requirement_text=requirement_text,
                semantic_match_count=semantic_match_count,
                top_scope_items=top_scope_items,
                generate_explanations=generate_explanations,
            )

        candidates = result["candidates"]
        chunk_matches = result["chunk_matches"]

        if not candidates:
            st.warning("No matching Scope Items found.")
            st.stop()

        st.subheader("GraphRAG Recommendations")

        table_rows = []

        for item in candidates:
            table_rows.append(
                {
                    "Scope Item ID": item["Scope Item ID"],
                    "Title": item["Title"],
                    "Country": item["Country"],
                    "Release": item["Release"],
                    "Final Score": item["Final Score"],
                    "Semantic Score": item.get("Semantic Score", 0),
                    "Lexical Score": item.get("Lexical Score", 0),
                    "Graph Score": item.get("Graph Score", 0),
                    "Rule Boost": item.get("Rule Boost", 0),
                    "Matched Intents": ", ".join(item.get("Matched Intents", [])),
                    "Recall Source": item.get("Recall Source", ""),
                    "Best Chunk Type": item.get("Best Chunk Type", ""),
                    "Source File": item.get("Source File", ""),
                }
            )

        st.dataframe(
            pd.DataFrame(table_rows),
            use_container_width=True,
            hide_index=True,
        )

        st.divider()

        st.subheader("Candidate Details")

        for rank, item in enumerate(candidates, start=1):
            with st.expander(
                f"#{rank} | {item['Scope Item ID']} | {item['Title']} | Final Score: {item['Final Score']}"
            ):
                graph = item["Graph Context"]
                related = item["Related Scope Items"]

                col_a, col_b, col_c = st.columns(3)

                col_a.metric("Semantic Score", item["Semantic Score"])
                col_b.metric("Graph Score", item["Graph Score"])
                col_c.metric("Final Score", item["Final Score"])

                st.markdown("### Best Evidence")
                st.write(item.get("Best Evidence"))

                st.markdown("### Graph Context")

                tab_roles, tab_steps, tab_apps, tab_md, tab_related, tab_explanation = (
                    st.tabs(
                        [
                            "Roles",
                            "Process Steps",
                            "Apps",
                            "Master Data",
                            "Related Scope Items",
                            "Explanation",
                        ]
                    )
                )

                with tab_roles:
                    st.write(graph.get("roles") or "No roles found.")

                with tab_steps:
                    process_steps = graph.get("process_steps") or []
                    if process_steps:
                        st.dataframe(
                            pd.DataFrame(process_steps),
                            use_container_width=True,
                            hide_index=True,
                        )
                    else:
                        st.write("No process steps found.")

                with tab_apps:
                    st.write(graph.get("apps") or "No apps found.")

                with tab_md:
                    st.write(graph.get("master_data") or "No master data found.")

                    st.markdown("### Integration Signals")
                    st.write(
                        graph.get("integration_signals")
                        or "No integration signals found."
                    )

                    st.markdown("### Accounting Impact")
                    st.write("Yes" if graph.get("accounting_impact") else "No")

                with tab_related:
                    if related:
                        st.dataframe(
                            pd.DataFrame(related),
                            use_container_width=True,
                            hide_index=True,
                        )
                    else:
                        st.write("No related scope items found.")

                with tab_explanation:
                    if item.get("Explanation"):
                        st.markdown(item["Explanation"])
                    else:
                        st.info(
                            "LLM explanation was not generated. Enable the checkbox and rerun."
                        )

        st.divider()

        st.subheader("Raw Matched Evidence Chunks")

        for row in chunk_matches:
            with st.expander(
                f"{row['scope_item_code']} | {row['chunk_type']} | similarity={row['similarity']:.4f}"
            ):
                st.write("Title:", row.get("title"))
                st.write("Source:", row.get("source_file_name"))
                st.write(row.get("chunk_text"))

    except Exception as exc:
        st.error("GraphRAG matching failed.")
        st.exception(exc)

    finally:
        if service:
            service.close()
