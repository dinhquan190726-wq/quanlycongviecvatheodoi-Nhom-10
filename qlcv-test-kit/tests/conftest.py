import json
import re
import time
from pathlib import Path

import pytest
import requests

import config
from conftest_driver import make_driver

RESULTS = []
SHOTS = Path("results/screenshots")


def _zid(node):
    m = node.get_closest_marker("zephyr")
    return m.args[0] if m else node.name


def _slug(s):
    return re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-")[:40]


@pytest.fixture(scope="session", autouse=True)
def warmup_backend():
    """Đánh thức server Render (free tier ngủ sau ~15 phút) để test không bị timeout oan."""
    if config.API_BASE_URL:
        try:
            requests.get(config.API_BASE_URL, timeout=120)
        except Exception as e:  # không chặn test
            print("warm-up lỗi:", e)


@pytest.fixture(scope="session")
def driver():
    SHOTS.mkdir(parents=True, exist_ok=True)
    d = make_driver()
    yield d
    d.quit()


@pytest.fixture(autouse=True)
def fresh_app(driver):
    """Mỗi test bắt đầu từ app sạch (xóa dữ liệu => đăng xuất)."""
    driver.execute_script("mobile: clearApp", {"appId": config.APP_PACKAGE})
    driver.activate_app(config.APP_PACKAGE)
    time.sleep(2)
    yield


@pytest.fixture
def shot(request, driver):
    """shot('ten-buoc') -> chụp ảnh đính kèm kết quả test."""
    paths = request.node._evidence = []

    def _shot(label):
        p = SHOTS / f"{_zid(request.node)}_{len(paths) + 1:02d}_{_slug(label)}.png"
        driver.save_screenshot(str(p))
        paths.append(str(p))

    return _shot




def pytest_sessionfinish(session):
    Path("results").mkdir(exist_ok=True)
    Path("results/results.json").write_text(json.dumps(RESULTS, ensure_ascii=False, indent=2), encoding="utf-8")
