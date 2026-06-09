import pandas as pd
import streamlit as st

from repositories.background_job_repository import BackgroundJobRepository
from services.auth_service import login_required, require_global_role, show_user_sidebar
from services.background_thread_launcher import start_job_in_background_thread
from utils.project_context import get_active_project_id, show_active_project_banner


def safe_autorefresh(enabled: bool, interval_ms: int = 5000) -> None:
    """
    Safe auto-refresh for Streamlit.

    Uses st.fragment if available.
    Falls back to manual refresh if not available.
    """

    if not enabled:
        return

    if hasattr(st, "fragment"):

        @st.fragment(run_every=f"{interval_ms / 1000}s")
        def _refresh_fragment():
            st.caption("Auto-refresh is active.")

        _refresh_fragment()
    else:
        st.info(
            "Auto-refresh requires a newer Streamlit version. "
            "Please use the Refresh button."
        )


st.set_page_config(
    page_title="Background Jobs",
    page_icon="⏳",
    layout="wide",
)

st.title("⏳ Background Jobs")

if "current_user" not in st.session_state:
    current_user = login_required()
else:
    current_user = st.session_state["current_user"]

# show_user_sidebar()
require_global_role("CONSULTANT")

show_active_project_banner()
project_id = get_active_project_id()

auto_refresh = st.checkbox(
    "Auto refresh every 5 seconds",
    value=False,
    help="Automatically refreshes job status while the job is running.",
)

repo = BackgroundJobRepository()

if project_id:
    jobs = repo.list_jobs_by_project(project_id=project_id, limit=100)
else:
    jobs = repo.list_jobs(limit=100)

if not jobs:
    st.info("No background jobs found.")
    st.stop()

job_df = pd.DataFrame(
    [
        {
            "ID": job.get("id"),
            "Type": job.get("job_type"),
            "Status": job.get("status"),
            "Progress": job.get("progress_percent"),
            "Current Step": job.get("current_step"),
            "Created By": job.get("created_by"),
            "Created At": job.get("created_at"),
            "Completed At": job.get("completed_at"),
        }
        for job in jobs
    ]
)

st.dataframe(
    job_df,
    use_container_width=True,
    hide_index=True,
)

job_options = {
    f"{job.get('status')} | {job.get('job_type')} | {job.get('created_at')} | {job.get('id')}": job.get(
        "id"
    )
    for job in jobs
}

selected_label = st.selectbox(
    "Select job",
    options=list(job_options.keys()),
)

job_id = job_options[selected_label]
job = repo.get_job(job_id)

if auto_refresh and job and job.get("status") == "RUNNING":
    safe_autorefresh(True, interval_ms=5000)
elif auto_refresh:
    st.caption("Auto-refresh will activate when the selected job is RUNNING.")

if not job:
    st.error("Selected job could not be loaded.")
    st.stop()

st.divider()

st.subheader("Job Details")

c1, c2, c3, c4 = st.columns(4)

c1.metric("Status", job.get("status"))
c2.metric("Progress", f"{job.get('progress_percent') or 0}%")
c3.metric("Type", job.get("job_type"))
c4.metric("Created By", job.get("created_by") or "")

st.progress((job.get("progress_percent") or 0) / 100)

st.write("Current step:", job.get("current_step"))

with st.expander("Input Payload"):
    st.json(job.get("input_payload") or {})

with st.expander("Output Payload"):
    st.json(job.get("output_payload") or {})

with st.expander("Logs"):
    logs = job.get("logs") or []

    if logs:
        st.dataframe(
            pd.DataFrame(logs),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No logs yet.")

if job.get("error_message"):
    with st.expander("Error Message"):
        st.code(job.get("error_message"))

st.divider()

a1, a2, a3 = st.columns([1, 1, 1])

with a1:
    if job.get("status") == "PENDING":
        if st.button(
            "Start Selected Job in Background", type="primary", key="start_job_button"
        ):
            try:
                # Mark as RUNNING immediately so the UI changes right away.
                # The runner will also mark it running, but this improves UX.
                repo.mark_running(
                    job_id,
                    current_step="Starting background thread...",
                )
                start_job_in_background_thread(job_id)
                st.success(
                    "Job started in background. The page will refresh to show progress."
                )
                st.rerun()
            except Exception as exc:
                st.error("Failed to start background job.")
                st.exception(exc)

with a2:
    if job.get("status") in ["PENDING", "RUNNING"]:
        if st.button("Cancel Job", key="cancel_job_button"):
            repo.cancel_job(job_id)
            st.success("Job cancelled.")
            st.rerun()

with a3:
    if st.button("Refresh", key="refresh_job_button"):
        st.rerun()
