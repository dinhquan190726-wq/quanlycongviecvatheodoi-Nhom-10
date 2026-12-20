"""Test cho vai trò THÀNH VIÊN (tài khoản QA_EMAIL) - chức năng trên màn chính."""
import time

import pytest
from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

import config
import locators as L
import pages as P

SPINNER = (AppiumBy.CLASS_NAME, "android.widget.ProgressBar")
SEARCH_BOX = L.edit(1)  # trên màn danh sách chỉ có 1 ô nhập: ô tìm kiếm


def chip(label):
    """Chip lọc: ViewGroup clickable, nhãn nằm ở content-desc."""
    return (AppiumBy.ACCESSIBILITY_ID, label)


def wait_list_loaded(driver, timeout=60):
    time.sleep(1)  # cho spinner kịp xuất hiện
    WebDriverWait(driver, timeout).until(EC.invisibility_of_element_located(SPINNER))


def stat_count(driver, label):
    """Số trên thẻ thống kê: TextView số đứng ngay trước TextView nhãn (đối chiếu dump màn chính)."""
    loc = (AppiumBy.XPATH,
           f"(//android.widget.TextView[@text='{label}'])[1]/preceding-sibling::android.widget.TextView[1]")
    return int(P.wait(driver, loc, 20).text)


@pytest.fixture
def logged(driver):
    P.login(driver, config.QA_EMAIL, config.QA_PASSWORD)
    assert P.logged_in(driver), "Đăng nhập thất bại - không thể test tiếp"
    wait_list_loaded(driver)


@pytest.mark.zephyr("MEM-01")
def test_search_found(driver, logged, shot):
    title = f"Task tim {P.unique('t')}"
    P.create_task(driver, title)
    assert P.visible(driver, P.task_row(title), 30), "Công việc mới không xuất hiện"
    P.type_into(driver, SEARCH_BOX, title)
    wait_list_loaded(driver)
    shot("tim-co-ket-qua")
    assert P.visible(driver, P.task_row(title), 15)


@pytest.mark.zephyr("MEM-02")
def test_search_not_found(driver, logged, shot):
    title = f"Task tim {P.unique('t')}"
    P.create_task(driver, title)
    assert P.visible(driver, P.task_row(title), 30), "Công việc mới không xuất hiện"
    P.type_into(driver, SEARCH_BOX, "zzz_khong_ton_tai_123")
    wait_list_loaded(driver)
    shot("tim-khong-co-ket-qua")
    assert not P.visible(driver, P.task_row(title), 5), "Từ khóa không khớp nhưng công việc vẫn hiện"


@pytest.mark.zephyr("MEM-03")
def test_filter_todo(driver, logged, shot):
    title = f"Task loc {P.unique('t')}"
    P.create_task(driver, title)
    assert P.visible(driver, P.task_row(title), 30), "Công việc mới không xuất hiện"
    P.tap(driver, chip("Cần làm"), timeout=15)
    wait_list_loaded(driver)
    shot("loc-can-lam")
    assert P.visible(driver, P.task_row(title), 15)


@pytest.mark.zephyr("MEM-04")
def test_filter_done_hides_todo(driver, logged, shot):
    title = f"Task loc {P.unique('t')}"
    P.create_task(driver, title)
    assert P.visible(driver, P.task_row(title), 30), "Công việc mới không xuất hiện"
    P.tap(driver, chip("Hoàn thành"), timeout=15)
    wait_list_loaded(driver)
    shot("loc-hoan-thanh")
    assert not P.visible(driver, P.task_row(title), 5), "Lọc Hoàn thành nhưng vẫn thấy việc Cần làm"


@pytest.mark.zephyr("MEM-05")
def test_stat_todo_increases(driver, logged, shot):
    before = stat_count(driver, "Cần làm")
    title = f"Task thong ke {P.unique('t')}"
    P.create_task(driver, title)
    assert P.visible(driver, P.task_row(title), 30), "Công việc mới không xuất hiện"
    wait_list_loaded(driver)
    WebDriverWait(driver, 20).until(lambda d: stat_count(d, "Cần làm") == before + 1)
    shot("thong-ke")
    assert stat_count(driver, "Cần làm") == before + 1
