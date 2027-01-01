"""Manual CI only: inspect a prior same-branch disposable run, emit counts only.

No raw log lines, URLs, identifiers from logs, or credentials are printed.
Uses the short-lived GitHub token supplied by Actions, read-only. Does not
inspect other branches, artifacts, deployed systems or provider accounts.
"""
import json
import os
import re
import resource
import subprocess
import tempfile

class LogDownloadError(ValueError):
    def __init__(self, category: str):
        self.category = category


MAX_LOG_BYTES = 32 * 1024 * 1024
REPO = re.compile(r"[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}\Z")
NUMBER = re.compile(r"[1-9][0-9]{0,19}\Z")
TARGETS = ("tests", "mongo-integration")
BRANCH = re.compile(r"[A-Za-z0-9_./-]{1,200}\Z")


def validate_context(repo: str, run_id: str, branch: str) -> None:
    if (not REPO.fullmatch(repo) or not NUMBER.fullmatch(run_id) or not BRANCH.fullmatch(branch)
            or ".." in branch or "//" in branch or branch.startswith("-") or branch.endswith("/")):
        raise ValueError("Invalid CI context")


def select_prior_run(payload: object, branch: str, current: str) -> str:
    if not isinstance(payload, dict) or not isinstance(payload.get("workflow_runs"), list):
        raise ValueError("Invalid runs response")
    for run in payload["workflow_runs"]:
        if not isinstance(run, dict):
            continue
        run_id = run.get("id")
        if (type(run_id) is int and NUMBER.fullmatch(str(run_id)) and str(run_id) != current
                and run.get("head_branch") == branch and run.get("event") == "workflow_dispatch"
                and run.get("status") == "completed" and run.get("conclusion") == "success"):
            return str(run_id)
    raise ValueError("No eligible prior run")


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


def api_json(path: str, *arguments: str) -> object:
    result = subprocess.run(["gh", "api", path, *arguments], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            timeout=60, check=True)
    if len(result.stdout) > 1024 * 1024:
        raise ValueError("Jobs response too large")
    return json.loads(result.stdout)


def api_log(repo: str, run_id: str, job_id: int) -> str:
    # Bound the file size on this Linux runner. No raw contents are retained
    # after the temporary file closes and no diagnostic output is echoed.
    def limit_file_size() -> None:
        resource.setrlimit(resource.RLIMIT_FSIZE, (MAX_LOG_BYTES, MAX_LOG_BYTES))
    with tempfile.TemporaryFile() as file:
        result = subprocess.run(["gh", "run", "view", run_id, "--job", str(job_id), "--log", "--repo", repo],
                                stdout=file, stderr=subprocess.PIPE,
                                timeout=90, check=False, preexec_fn=limit_file_size)
        if result.returncode != 0:
            # The CLI may include a signed URL in stderr; classify without
            # printing any part of it. Do not store diagnostic text.
            error = result.stderr.decode("utf-8", errors="replace").lower()
            category = next((code for code in ("301", "302", "307", "308", "401", "403", "404", "429", "500", "502", "503")
                             if re.search(r"\b" + code + r"\b", error)), None)
            if category is None:
                terms = ("eof", "redirect", "permission", "unauthorized", "forbidden", "not found",
                         "connection", "network", "timeout", "certificate", "tls", "dns", "binary",
                         "too large", "write", "file", "limit", "api", "authentication", "http",
                         "failed", "error", "unavailable", "stdout", "stderr", "redirects")
                category = next((term for term in terms if term in error), "other")
            raise LogDownloadError(f"{category}; exit {result.returncode}; stderr bytes {len(result.stderr)}; output bytes {file.tell()}")
        size = file.tell()
        if not 0 < size < MAX_LOG_BYTES:
            raise ValueError("Invalid log size")
        file.seek(0)
        return file.read().decode("utf-8", errors="replace")


def main() -> None:
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    current = os.environ.get("GITHUB_RUN_ID", "")
    branch = os.environ.get("GITHUB_REF_NAME", "")
    validate_context(repo, current, branch)
    stage = "select completed prior run"
    try:
        runs = api_json(f"repos/{repo}/actions/workflows/backend-ci.yml/runs", "-X", "GET",
                        "-f", f"branch={branch}", "-f", "event=workflow_dispatch",
                        "-f", "status=success", "-f", "per_page=20")
        run_id = select_prior_run(runs, branch, current)
        stage = "list prior run jobs"
        jobs = selected_jobs(api_json(f"repos/{repo}/actions/runs/{run_id}/jobs?per_page=100"), run_id)
        stage = "download backend test log"
        backend_log = api_log(repo, run_id, jobs["tests"])
        stage = "download replica test log"
        replica_log = api_log(repo, run_id, jobs["mongo-integration"])
        stage = "inspect fixed result markers"
        test_count, replica_count = inspect_logs(backend_log, replica_log)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        # Only this fixed stage and exception category are exposed; neither API
        # messages nor raw log contents are printed.
        category = (f"download category {error.category}" if isinstance(error, LogDownloadError)
                    else "command failed" if isinstance(error, subprocess.CalledProcessError)
                    else "command timed out" if isinstance(error, subprocess.TimeoutExpired)
                    else "unexpected input")
        print(f"::error title=Disposable CI log inspection::{stage}: {category}; no raw log disclosed.")
        raise SystemExit(1) from None
    print(f"::notice title=Disposable CI log inspection::Prior run {run_id}: backend {test_count} passed; "
          f"replica {replica_count} cases and no skips. No raw logs disclosed.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError):
        raise SystemExit("Could not inspect disposable CI logs; no raw details disclosed.") from None
