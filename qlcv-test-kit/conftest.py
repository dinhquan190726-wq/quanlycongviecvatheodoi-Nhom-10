import json, re, time
from pathlib import Path
import pytest, requests
import config
from conftest_driver import make_driver
from visual_annotator import render_annotated_result

RESULTS = []
SHOTS = Path("results/screenshots")
SUMMARY_COUNTS = {"Pass": 0, "Fail": 0, "Blocked": 0}

def _zid(node):
    m = node.get_closest_marker("zephyr")
    return m.args[0] if m else node.name

def _slug(s):
    return re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-")[:40]

def _extract_clean_error(call, doc):
    if not hasattr(call, "excinfo") or not call.excinfo:
        return f"Lỗi thực thi ở bước: {doc}"
    first_line = str(call.excinfo.value).splitlines()[0].strip() if str(call.excinfo.value).strip() else ""
    if "assert " in first_line:
        first_line = first_line.split("assert ")[0].strip()
    if call.excinfo.typename == "TimeoutException" or not first_line:
        return f"Không tìm thấy phần tử giao diện hoặc hết thời gian chờ ở bước: {doc}"
    return first_line

@pytest.fixture(scope="session", autouse=True)
def warmup_backend():
    if config.API_BASE_URL:
        try:
            requests.get(config.API_BASE_URL, timeout=120)
        except Exception as e:
            print("warm-up lỗi:", e)

@pytest.fixture(scope="session")
def driver():
    SHOTS.mkdir(parents=True, exist_ok=True)
    d = make_driver()
    yield d
    d.quit()

@pytest.fixture(autouse=True)
def fresh_app(driver):
    driver.execute_script("mobile: clearApp", {"appId": config.APP_PACKAGE})
    driver.activate_app(config.APP_PACKAGE)
    time.sleep(2)
    yield

@pytest.fixture
def shot(request, driver):
    paths = request.node._evidence = []
    def _shot(label):
        p = SHOTS / f"{_zid(request.node)}_{len(paths) + 1:02d}_{_slug(label)}.png"
        driver.save_screenshot(str(p))
        paths.append(str(p))
    return _shot

@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    if rep.when != "call" and not (rep.when == "setup" and rep.failed):
        return

    test_id = _zid(item)
    doc = (item.function.__doc__ or item.name).strip()
    paths = getattr(item, "_evidence", [])
    d = item.funcargs.get("driver")

    if rep.passed:
        status, reason = "Pass", f"Hoàn thành đúng kịch bản: {doc}"
    elif rep.skipped:
        status, reason = "Blocked", str(rep.longrepr).replace("Skipped:", "").strip()
    else:
        err_msg = _extract_clean_error(call, doc)
        if any(k in err_msg for k in ("MaxRetryError", "Connection refused", "Đăng nhập thất bại", "connected Android device")):
            status, reason = "Blocked", f"Bị chặn do lỗi hệ thống/tiền điều kiện: {err_msg}"
        else:
            status, reason = "Fail", err_msg

    SUMMARY_COUNTS[status] += 1
    if d is not None:
        SHOTS.mkdir(parents=True, exist_ok=True)
        p = SHOTS / f"{test_id}_{len(paths) + 1:02d}_FINAL-{status.upper()}.png"
        try:
            render_annotated_result(d, p, test_id, status, reason)
            paths.append(str(p))
        except Exception:
            pass

    RESULTS.append({
        "zephyr_id": test_id, "nodeid": item.nodeid, "status": status,
        "duration_ms": int(rep.duration * 1000),
        "error": reason if status != "Pass" else "", "screenshots": paths
    })

def pytest_sessionfinish(session):
    Path("results").mkdir(exist_ok=True)
    Path("results/results.json").write_text(json.dumps(RESULTS, ensure_ascii=False, indent=2), encoding="utf-8")

def pytest_terminal_summary(terminalreporter, exitstatus, config):
    terminalreporter.write_sep("=", "TỔNG KẾT TRẠNG THÁI KIỂM THỬ (PASS / FAIL / BLOCKED)")
    terminalreporter.write_line(f"  PASS    : {SUMMARY_COUNTS['Pass']}")
    terminalreporter.write_line(f"  FAIL    : {SUMMARY_COUNTS['Fail']}")
    terminalreporter.write_line(f"  BLOCKED : {SUMMARY_COUNTS['Blocked']}")
