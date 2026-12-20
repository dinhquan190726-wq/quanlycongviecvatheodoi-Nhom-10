import requests
import config


class ApiError(RuntimeError):
    pass


def _check(r):
    if not r.ok:
        raise ApiError(f"{r.request.method} {r.url} -> {r.status_code}: {r.text[:500]}")
    return r.json() if r.text.strip() else {}


class Zephyr:
    """Zephyr Scale Cloud API v2."""

    def __init__(self):
        if not config.ZEPHYR_TOKEN:
            raise SystemExit("Thiếu ZEPHYR_TOKEN trong .env")
        self.s = requests.Session()
        self.s.headers.update({"Authorization": f"Bearer {config.ZEPHYR_TOKEN}",
                               "Content-Type": "application/json"})
        self.base = config.ZEPHYR_BASE_URL.rstrip("/")

    def _req(self, method, path, **kw):
        return _check(self.s.request(method, self.base + path, timeout=60, **kw))

    def create_test_case(self, name, objective="", precondition="", priority="Normal",
                         labels=None, folder_id=None):
        body = {"projectKey": config.JIRA_PROJECT_KEY, "name": name, "objective": objective,
                "precondition": precondition, "priorityName": priority, "labels": labels or []}
        if folder_id:
            body["folderId"] = int(folder_id)
        return self._req("POST", "/testcases", json=body)  # -> {"key": "QLCV-T1", ...}

    def set_steps(self, case_key, steps):
        items = [{"inline": {"description": d, "testData": t, "expectedResult": e}} for d, t, e in steps]
        return self._req("POST", f"/testcases/{case_key}/teststeps",
                         json={"mode": "OVERWRITE", "items": items})

    def create_cycle(self, name, description=""):
        return self._req("POST", "/testcycles", json={
            "projectKey": config.JIRA_PROJECT_KEY, "name": name, "description": description})

    def create_execution(self, case_key, cycle_key, status, comment="", duration_ms=0):
        return self._req("POST", "/testexecutions", json={
            "projectKey": config.JIRA_PROJECT_KEY, "testCaseKey": case_key, "testCycleKey": cycle_key,
            "statusName": status, "executionTime": int(duration_ms), "comment": comment})

    def link_issue_to_execution(self, execution_key, issue_id):
        return self._req("POST", f"/testexecutions/{execution_key}/links/issues",
                         json={"issueId": int(issue_id)})


class Jira:
    """Jira Cloud REST API v3 - dùng để đính kèm ảnh kết quả (Zephyr API không có upload cho execution)."""

    def __init__(self):
        if not (config.JIRA_BASE_URL and config.JIRA_EMAIL and config.JIRA_API_TOKEN):
            raise SystemExit("Thiếu JIRA_BASE_URL / JIRA_EMAIL / JIRA_API_TOKEN trong .env")
        self.auth = (config.JIRA_EMAIL, config.JIRA_API_TOKEN)
        self.base = config.JIRA_BASE_URL

    def create_issue(self, summary, text):
        adf = {"type": "doc", "version": 1,
               "content": [{"type": "paragraph", "content": [{"type": "text", "text": text}]}]}
        r = requests.post(f"{self.base}/rest/api/3/issue", auth=self.auth, timeout=60, json={
            "fields": {"project": {"key": config.JIRA_PROJECT_KEY}, "summary": summary,
                       "issuetype": {"name": config.JIRA_ISSUE_TYPE}, "description": adf}})
        return _check(r)  # {"id": "10001", "key": "QLCV-12"}

    def attach(self, issue_key, paths):
        for p in paths:  # mỗi lần 1 file để dễ định vị lỗi
            with open(p, "rb") as f:
                r = requests.post(f"{self.base}/rest/api/3/issue/{issue_key}/attachments", auth=self.auth,
                                  headers={"X-Atlassian-Token": "no-check"}, timeout=120,
                                  files=[("file", (p.split("/")[-1].split("\\")[-1], f, "image/png"))])
            _check(r)
