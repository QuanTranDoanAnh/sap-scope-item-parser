import threading
import traceback

from services.background_job_runner import BackgroundJobRunner


def start_job_in_background_thread(job_id: str) -> threading.Thread:
    """
    Starts a job in a daemon thread.

    Important:
    - Do not call Streamlit APIs inside the thread.
    - Job progress must be written to Supabase.
    - Streamlit page should only poll Supabase.
    """

    thread = threading.Thread(
        target=_run_job_safely,
        args=(job_id,),
        daemon=True,
    )

    thread.start()

    return thread


def _run_job_safely(job_id: str) -> None:
    try:
        runner = BackgroundJobRunner()
        runner.run_job(job_id)
    except Exception:
        # BackgroundJobRunner already marks failed in most cases.
        # This is only a final safety net.
        print(traceback.format_exc())
