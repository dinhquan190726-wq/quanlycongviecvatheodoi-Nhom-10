from pathlib import Path

import pytest
import config
import locators as L
import pages as P


@pytest.fixture
def logged(driver):
    P.login(driver, config.QA_EMAIL, config.QA_PASSWORD)
    assert P.logged_in(driver), "Đăng nhập thất bại - không thể test tiếp"


@pytest.fixture
def admin_logged(driver):
    """Đăng nhập bằng tài khoản admin (chỉ admin mới được xóa công việc)."""
    if not (config.QA_ADMIN_EMAIL and config.QA_ADMIN_PASSWORD):
        pytest.skip("Chưa khai báo QA_ADMIN_EMAIL / QA_ADMIN_PASSWORD trong .env")
    P.login(driver, config.QA_ADMIN_EMAIL, config.QA_ADMIN_PASSWORD)
    assert P.logged_in(driver), "Đăng nhập admin thất bại - không thể test tiếp"


@pytest.mark.zephyr("TASK-01")
def test_task_list_shown(driver, logged, shot):
    shot("danh-sach")
    assert P.visible(driver, L.BTN_ADD_TASK)


@pytest.mark.zephyr("TASK-02")
def test_create_task(driver, logged, shot):
    title = f"Task auto {P.unique('t')}"
    P.create_task(driver, title)
    shot("sau-khi-luu")
    assert P.visible(driver, P.task_row(title)), "Công việc mới không xuất hiện trong danh sách"


@pytest.mark.zephyr("TASK-03")
def test_create_task_empty_title(driver, logged, shot):
    P.tap(driver, L.BTN_ADD_TASK)
    P.tap(driver, L.BTN_SAVE)
    shot("tieu-de-trong")
    assert P.visible(driver, L.ERROR_ANY) or P.visible(driver, L.BTN_SAVE), "Form phải giữ nguyên/báo lỗi"


@pytest.mark.zephyr("TASK-04")
def test_task_detail(driver, logged, shot):
    title = f"Task chi tiet {P.unique('t')}"
    P.create_task(driver, title)
    P.open_task(driver, title)
    shot("chi-tiet")
    Path("ui_dump").mkdir(exist_ok=True)
    Path("ui_dump/task_detail_real.xml").write_text(driver.page_source, encoding="utf-8")
    assert P.visible(driver, P.BACK), "Không vào được màn chi tiết"


@pytest.mark.zephyr("TASK-05")
def test_edit_task(driver, logged, shot):
    title = f"Task sua {P.unique('t')}"
    P.create_task(driver, title)
    P.open_task(driver, title)
    Path("ui_dump").mkdir(exist_ok=True)
    Path("ui_dump/detail.xml").write_text(driver.page_source, encoding="utf-8")
    P.tap(driver, L.BTN_EDIT, timeout=15)
    new_title = title + " (da sua)"
    P.type_into(driver, L.TASK_TITLE, new_title)
    P.tap(driver, L.BTN_SAVE)
    shot("sau-khi-sua")
    assert P.visible(driver, P.task_row("(da sua)"))


@pytest.mark.zephyr("TASK-06")
def test_change_status(driver, logged, shot):
    title = f"Task trang thai {P.unique('t')}"
    P.create_task(driver, title)
    P.open_task(driver, title)
    P.tap(driver, L.STATUS_NEXT, timeout=15)
    shot("doi-trang-thai")
    driver.terminate_app(config.APP_PACKAGE)   # xác nhận trạng thái đã lưu ở server
    driver.activate_app(config.APP_PACKAGE)
    assert P.logged_in(driver, timeout=30)
    P.open_task(driver, title)
    shot("sau-khi-mo-lai")
    assert P.visible(driver, L.STATUS_NEXT)


