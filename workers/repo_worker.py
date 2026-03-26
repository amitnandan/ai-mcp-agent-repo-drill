import threading
from tools.repo_tool import analyze_public_repo
from workers.job_store import update_job


def run_repo_analysis(job_id, repo_url):

    try:
        update_job(job_id, "running")

        result = analyze_public_repo(repo_url)

        update_job(job_id, "completed", result)

    except Exception as e:
        update_job(job_id, "failed", str(e))


def start_background_job(job_id, repo_url):

    thread = threading.Thread(
        target=run_repo_analysis,
        args=(job_id, repo_url)
    )

    thread.start()