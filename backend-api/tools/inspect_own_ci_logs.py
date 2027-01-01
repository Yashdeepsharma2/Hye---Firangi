"""Manual CI only: inspect this run's disposable test logs, emit counts only.

No raw log lines, URLs, identifiers from logs, or credentials are printed.
Uses the short-lived GitHub token supplied by Actions, read-only. Does not
inspect other runs, artifacts, deployed systems or provider accounts.
"""
import json
import os
import re
import resource
import subprocess
import tempfile

MAX_LOG_BYTES = 32 * 1024 * 1024
REPO = re.compile(r"[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}\Z")
NUMBER = re.compile(r"[1-9][0-9]{0,19}\Z")
TARGETS = ("tests", "mongo-integration")


def validate_context(repo: str, run_id: str) -> None:
    if not REPO.fullmatch(repo) or not NUMBER.fullmatch(run_id):
        raise ValueError("Invalid CI context")


def selected_jobs(payload: object, run_id: str) -> dict[str, int]:
    if not isinstance(payload, dict) or not isinstance(payload.get("jobs"), list):
        raise ValueError("Invalid jobs response")
    selected: dict[str, int] = {}
    for job in payload["jobs"]:
        if not isinstance(job, dict) or job.get("name") not in TARGETS:
            continue
        name = job["name"]
        job_id = job.get("id")
        if (name in selected or type(job_id) is not int or job_id <= 0 or
                str(job.get("run_id")) != run_id or job.get("status") != "completed" or
                job.get("conclusion") != "success"):
            raise ValueError("Unexpected CI job state")
        selected[name] = job_id
    if set(selected) != set(TARGETS):
        raise ValueError("Required CI jobs missing")
    return selected


def inspect_logs(test_log: str, mongo_log: str) -> tuple[int, int]:
    # Match only fixed output emitted by our own tests/scripts; never print a
    # line from the logs. Require positive counts and reject ambiguous repeats.
    backend = re.findall(r"(?:^|\s)([1-9][0-9]*) passed(?:, [0-9]+ skipped)?(?:, [0-9]+ warnings?)? in [0-9.]+s(?:\s|$)", test_log)
    replica = re.findall(r"(?:^|\s)Replica job recorded ([1-9][0-9]*) tests and no skips(?:\s|$)", mongo_log)
    if len(backend) != 1 or len(replica) != 1:
        raise ValueError("Expected result markers missing or ambiguous")
    return int(backend[0]), int(replica[0])


def api_json(path: str) -> object:
    result = subprocess.run(["gh", "api", path], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            timeout=60, check=True)
    if len(result.stdout) > 1024 * 1024:
        raise ValueError("Jobs response too large")
    return json.loads(result.stdout)


def api_log(path: str) -> str:
    # Bound the file size on this Linux runner. No raw contents are retained
    # after the temporary file closes and no diagnostic output is echoed.
    def limit_file_size() -> None:
        resource.setrlimit(resource.RLIMIT_FSIZE, (MAX_LOG_BYTES, MAX_LOG_BYTES))
    with tempfile.TemporaryFile() as file:
        subprocess.run(["gh", "api", path], stdout=file, stderr=subprocess.DEVNULL,
                       timeout=90, check=True, preexec_fn=limit_file_size)
        size = file.tell()
        if not 0 < size < MAX_LOG_BYTES:
            raise ValueError("Invalid log size")
        file.seek(0)
        return file.read().decode("utf-8", errors="replace")


def main() -> None:
    repo, run_id = os.environ.get("GITHUB_REPOSITORY", ""), os.environ.get("GITHUB_RUN_ID", "")
    validate_context(repo, run_id)
    stage = "list jobs"
    try:
        jobs = selected_jobs(api_json(f"repos/{repo}/actions/runs/{run_id}/jobs?per_page=100"), run_id)
        stage = "download backend test log"
        backend_log = api_log(f"repos/{repo}/actions/jobs/{jobs['tests']}/logs")
        stage = "download replica test log"
        replica_log = api_log(f"repos/{repo}/actions/jobs/{jobs['mongo-integration']}/logs")
        stage = "inspect fixed result markers"
        test_count, replica_count = inspect_logs(backend_log, replica_log)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        # Only this fixed stage and exception category are exposed; neither API
        # messages nor raw log contents are printed.
        category = ("command failed" if isinstance(error, subprocess.CalledProcessError)
                    else "command timed out" if isinstance(error, subprocess.TimeoutExpired)
                    else "unexpected input")
        print(f"::error title=Disposable CI log inspection::{stage}: {category}; no raw log disclosed.")
        raise SystemExit(1) from None
    print(f"::notice title=Disposable CI log inspection::Backend {test_count} passed; "
          f"replica {replica_count} cases and no skips. No raw logs disclosed.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError):
        raise SystemExit("Could not inspect disposable CI logs; no raw details disclosed.") from None
