import re
import pytest
from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import locators as L
import pages as P

MGR_EMAIL, MGR_PASS = "quanly@t.vn", "123456"
MEM_EMAIL, MEM_PASS = "tva@t.vn", "123456"

def _wait_loaded(driver):
    WebDriverWait(driver, 30).until(
        EC.invisibility_of_element_located((AppiumBy.CLASS_NAME, "android.widget.ProgressBar"))
    )

def _scroll_down(driver):
    s = driver.get_window_size()
    driver.swipe(s["width"] // 2, int(s["height"] * 0.8), s["width"] // 2, int(s["height"] * 0.25), 500)

def _stat_count(driver, label):
    _wait_loaded(driver)
    el = driver.find_element(AppiumBy.XPATH, f"//*[@text='{label}']/preceding-sibling::android.widget.TextView[1]")
    return int(re.sub(r"\D", "", el.text))

def _create_assigned_task(driver, title, desc="Mô tả test", due_date="", assign_a=True):
    P.tap(driver, L.BTN_ADD_TASK)
    P.type_into(driver, L.TASK_TITLE, title)
    if desc:
        P.type_into(driver, L.TASK_DESC, desc)
    if due_date:
        P.type_into(driver, L.edit(3), due_date)
    if assign_a:
        _scroll_down(driver)
        if P.visible(driver, L.text_contains("Thành Viên A"), timeout=3):
            P.tap(driver, L.text_contains("Thành Viên A"))
    s = driver.get_window_size()
    for _ in range(3):
        if P.visible(driver, L.BTN_SAVE, timeout=1):
            break
        driver.swipe(s["width"] // 2, int(s["height"] * 0.8), s["width"] // 2, int(s["height"] * 0.2), 400)
    P.tap(driver, L.BTN_SAVE)
    _wait_loaded(driver)

@pytest.mark.zephyr("WF-01")
def test_wf01_task_detail_full_ui(driver):
    """[WF-01] Màn hình chi tiết hiển thị đủ thông tin."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    assert P.logged_in(driver), "Đăng nhập Quản lý thất bại"
    t = P.unique("WF01")
    _create_assigned_task(driver, t, "Mô tả WF01", "2027-05-20", False)
    P.open_task(driver, t)
    assert P.visible(driver, P.BACK, 8) and P.visible(driver, L.BTN_EDIT, 5), "Thiếu nút Quay lại hoặc Sửa"
    assert P.visible(driver, L.text_contains("Ưu tiên:"), 5) and P.visible(driver, L.text_contains("20/05/2027"), 5), "Thiếu Ưu tiên hoặc Hạn"
    assert P.visible(driver, L.text_contains("Chuyển trạng thái"), 5), "Thiếu mục Chuyển trạng thái"
    _scroll_down(driver)
    assert P.visible(driver, L.text_contains("Lịch sử"), 5), "Thiếu mục Lịch sử"

@pytest.mark.zephyr("WF-02")
def test_wf02_default_values_missing_data(driver):
    """[WF-02] Hiển thị mặc định khi thiếu dữ liệu."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("WF02")
    _create_assigned_task(driver, t, "", "", False)
    P.open_task(driver, t)
    assert P.visible(driver, L.text_contains("Chưa có mô tả"), 8), "Thiếu 'Chưa có mô tả'"
    assert P.visible(driver, L.text_contains("Chưa gán"), 5) and P.visible(driver, L.text_contains("Không có hạn"), 5), "Thiếu 'Chưa gán' hoặc 'Không có hạn'"

@pytest.mark.zephyr("WF-03")
def test_wf03_todo_buttons_manager(driver):
    """[WF-03] Việc Cần làm: Quản lý chỉ thấy '→ Đang làm'."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("WF03")
    _create_assigned_task(driver, t, assign_a=False)
    P.open_task(driver, t)
    assert P.visible(driver, L.text_contains("→ Đang làm"), 8), "Thiếu nút '→ Đang làm'"
    assert not P.visible(driver, L.text_contains("→ Chờ duyệt"), 2) and not P.visible(driver, L.text_contains("→ Hoàn thành"), 2), "Thừa nút chuyển trạng thái"

@pytest.mark.zephyr("WF-04")
def test_wf04_in_progress_two_buttons(driver):
    """[WF-04] Việc Đang làm: có '→ Cần làm' và '→ Chờ duyệt'."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("WF04")
    _create_assigned_task(driver, t, assign_a=False)
    P.open_task(driver, t)
    P.tap(driver, L.text_contains("→ Đang làm"))
    assert P.visible(driver, L.text_contains("→ Cần làm"), 8) and P.visible(driver, L.text_contains("→ Chờ duyệt"), 5), "Thiếu 2 nút chuyển trạng thái"
    assert not P.visible(driver, L.text_contains("→ Hoàn thành"), 2), "Không được hiện nút '→ Hoàn thành'"

@pytest.mark.zephyr("WF-05")
def test_wf05_in_review_buttons_manager(driver):
    """[WF-05] Việc Chờ duyệt: Quản lý thấy '→ Đang làm' và '→ Hoàn thành'."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("WF05")
    _create_assigned_task(driver, t, assign_a=False)
    P.open_task(driver, t)
    P.tap(driver, L.text_contains("→ Đang làm"))
    P.tap(driver, L.text_contains("→ Chờ duyệt"))
    assert P.visible(driver, L.text_contains("→ Đang làm"), 8) and P.visible(driver, L.text_contains("→ Hoàn thành"), 5), "Quản lý thiếu nút duyệt Hoàn thành"

@pytest.mark.zephyr("WF-06")
def test_wf06_done_no_action_member(driver):
    """[WF-06] Việc Hoàn thành: Thành viên không có nút chuyển trạng thái."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("WF06")
    _create_assigned_task(driver, t, assign_a=True)
    P.open_task(driver, t)
    for b in ("→ Đang làm", "→ Chờ duyệt", "→ Hoàn thành"): P.tap(driver, L.text_contains(b))
    P.tap(driver, P.BACK); P.tap(driver, L.BTN_LOGOUT)
    P.login(driver, MEM_EMAIL, MEM_PASS)
    P.open_task(driver, t)
    assert P.visible(driver, L.text_contains("Bạn không có thao tác chuyển trạng thái nào"), 8), "Thiếu thông báo không có thao tác chuyển"

@pytest.mark.zephyr("WF-07")
def test_wf07_overdue_badge(driver):
    """[WF-07] Dấu hiệu quá hạn trong chi tiết."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("WF07")
    _create_assigned_task(driver, t, due_date="2020-01-01", assign_a=False)
    P.open_task(driver, t)
    assert P.visible(driver, L.text_any("Quá hạn"), 8), "Thiếu badge 'Quá hạn'"
    for b in ("→ Đang làm", "→ Chờ duyệt", "→ Hoàn thành"): P.tap(driver, L.text_contains(b))
    assert not P.visible(driver, L.text_any("Quá hạn"), 3), "Việc đã Hoàn thành vẫn hiện 'Quá hạn'"

@pytest.mark.zephyr("WF-08")
def test_wf08_delete_button_permission(driver):
    """[WF-08] Nút 'Xoá công việc' chỉ hiển thị với Quản lý."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("WF08")
    _create_assigned_task(driver, t, assign_a=True)
    P.open_task(driver, t); _scroll_down(driver)
    assert P.visible(driver, L.text_contains("Xoá công việc"), 8), "Quản lý thiếu nút Xoá công việc"
    P.tap(driver, P.BACK); P.tap(driver, L.BTN_LOGOUT)
    P.login(driver, MEM_EMAIL, MEM_PASS)
    P.open_task(driver, t); _scroll_down(driver)
    assert not P.visible(driver, L.text_contains("Xoá công việc"), 3), "Thành viên vẫn thấy nút Xoá công việc"

@pytest.mark.zephyr("WF-09")
def test_wf09_member_todo_to_doing(driver):
    """[WF-09] Thành viên chuyển Cần làm → Đang làm."""
    P.login(driver, MEM_EMAIL, MEM_PASS)
    t = P.unique("WF09")
    P.create_task(driver, t)
    P.open_task(driver, t)
    P.tap(driver, L.text_contains("→ Đang làm"))
    assert P.visible(driver, L.text_any("Đang làm"), 8), "Không đổi sang Đang làm"
    _scroll_down(driver)
    assert P.visible(driver, L.text_contains("Cần làm → Đang làm"), 8), "Lịch sử thiếu dòng chuyển trạng thái"

@pytest.mark.zephyr("WF-10")
def test_wf10_member_doing_to_review(driver):
    """[WF-10] Thành viên chuyển Đang làm → Chờ duyệt."""
    P.login(driver, MEM_EMAIL, MEM_PASS)
    t = P.unique("WF10")
    P.create_task(driver, t)
    P.open_task(driver, t)
    P.tap(driver, L.text_contains("→ Đang làm"))
    P.tap(driver, L.text_contains("→ Chờ duyệt"))
    assert P.visible(driver, L.text_any("Chờ duyệt"), 8) and not P.visible(driver, L.text_contains("→ Hoàn thành"), 2), "Sai trạng thái hoặc nút"

@pytest.mark.zephyr("WF-06")
def test_wf06_done_no_action_member(driver):
    """[WF-06] Việc Hoàn thành: Thành viên không có nút chuyển trạng thái."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("WF06")
    _create_assigned_task(driver, t, assign_a=True)
    P.open_task(driver, t)
    for b in ("→ Đang làm", "→ Chờ duyệt", "→ Hoàn thành"): P.tap(driver, L.text_contains(b))
    P.tap(driver, P.BACK); P.tap(driver, L.BTN_LOGOUT)
    P.login(driver, MEM_EMAIL, MEM_PASS)
    P.open_task(driver, t)
    assert P.visible(driver, L.text_contains("Bạn không có thao tác chuyển trạng thái nào"), 8), "Thiếu thông báo không có thao tác chuyển"

@pytest.mark.zephyr("WF-07")
def test_wf07_overdue_badge(driver):
    """[WF-07] Dấu hiệu quá hạn trong chi tiết."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("WF07")
    _create_assigned_task(driver, t, due_date="2020-01-01", assign_a=False)
    P.open_task(driver, t)
    assert P.visible(driver, L.text_any("Quá hạn"), 8), "Thiếu badge 'Quá hạn'"
    for b in ("→ Đang làm", "→ Chờ duyệt", "→ Hoàn thành"): P.tap(driver, L.text_contains(b))
    assert not P.visible(driver, L.text_any("Quá hạn"), 3), "Việc đã Hoàn thành vẫn hiện 'Quá hạn'"

@pytest.mark.zephyr("WF-08")
def test_wf08_delete_button_permission(driver):
    """[WF-08] Nút 'Xoá công việc' chỉ hiển thị với Quản lý."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("WF08")
    _create_assigned_task(driver, t, assign_a=True)
    P.open_task(driver, t); _scroll_down(driver)
    assert P.visible(driver, L.text_contains("Xoá công việc"), 8), "Quản lý thiếu nút Xoá công việc"
    P.tap(driver, P.BACK); P.tap(driver, L.BTN_LOGOUT)
    P.login(driver, MEM_EMAIL, MEM_PASS)
    P.open_task(driver, t); _scroll_down(driver)
    assert not P.visible(driver, L.text_contains("Xoá công việc"), 3), "Thành viên vẫn thấy nút Xoá công việc"

@pytest.mark.zephyr("WF-09")
def test_wf09_member_todo_to_doing(driver):
    """[WF-09] Thành viên chuyển Cần làm → Đang làm."""
    P.login(driver, MEM_EMAIL, MEM_PASS)
    t = P.unique("WF09")
    P.create_task(driver, t)
    P.open_task(driver, t)
    P.tap(driver, L.text_contains("→ Đang làm"))
    assert P.visible(driver, L.text_any("Đang làm"), 8), "Không đổi sang Đang làm"
    _scroll_down(driver)
    assert P.visible(driver, L.text_contains("Cần làm → Đang làm"), 8), "Lịch sử thiếu dòng chuyển trạng thái"

@pytest.mark.zephyr("WF-10")
def test_wf10_member_doing_to_review(driver):
    """[WF-10] Thành viên chuyển Đang làm → Chờ duyệt."""
    P.login(driver, MEM_EMAIL, MEM_PASS)
    t = P.unique("WF10")
    P.create_task(driver, t)
    P.open_task(driver, t)
    P.tap(driver, L.text_contains("→ Đang làm"))
    P.tap(driver, L.text_contains("→ Chờ duyệt"))
    assert P.visible(driver, L.text_any("Chờ duyệt"), 8) and not P.visible(driver, L.text_contains("→ Hoàn thành"), 2), "Sai trạng thái hoặc nút"

@pytest.mark.zephyr("WF-11")
def test_wf11_member_cannot_approve(driver):
    """[WF-11] Thành viên không thể tự duyệt Hoàn thành."""
    P.login(driver, MEM_EMAIL, MEM_PASS)
    t = P.unique("WF11")
    P.create_task(driver, t)
    P.open_task(driver, t)
    P.tap(driver, L.text_contains("→ Đang làm")); P.tap(driver, L.text_contains("→ Chờ duyệt"))
    assert not P.visible(driver, L.text_contains("→ Hoàn thành"), 3) and P.visible(driver, L.text_contains("→ Đang làm"), 5), "Thành viên thấy nút Hoàn thành"

@pytest.mark.zephyr("WF-12")
def test_wf12_manager_approve_done(driver):
    """[WF-12] Quản lý duyệt Chờ duyệt → Hoàn thành."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("WF12")
    _create_assigned_task(driver, t, assign_a=True)
    P.open_task(driver, t)
    for b in ("→ Đang làm", "→ Chờ duyệt", "→ Hoàn thành"): P.tap(driver, L.text_contains(b))
    assert P.visible(driver, L.text_any("Hoàn thành"), 8), "Không đổi thành Hoàn thành"
    _scroll_down(driver)
    assert P.visible(driver, L.text_contains("Chờ duyệt → Hoàn thành"), 8), "Lịch sử thiếu dòng duyệt Hoàn thành"

@pytest.mark.zephyr("WF-13")
def test_wf13_manager_reopen_done(driver):
    """[WF-13] Quản lý mở lại việc Hoàn thành → Đang làm."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("WF13")
    _create_assigned_task(driver, t, due_date="2020-01-01", assign_a=False)
    P.open_task(driver, t)
    for b in ("→ Đang làm", "→ Chờ duyệt", "→ Hoàn thành", "→ Đang làm"): P.tap(driver, L.text_contains(b))
    assert P.visible(driver, L.text_any("Đang làm"), 8) and P.visible(driver, L.text_any("Quá hạn"), 5), "Lỗi khi mở lại việc quá hạn"

@pytest.mark.zephyr("WF-14")
def test_wf14_full_lifecycle(driver):
    """[WF-14] Chạy trọn vòng đời một việc."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("Vòng đời")
    _create_assigned_task(driver, t, assign_a=False)
    P.open_task(driver, t)
    for b, badge in [("→ Đang làm", "Đang làm"), ("→ Chờ duyệt", "Chờ duyệt"), ("→ Hoàn thành", "Hoàn thành"), ("→ Đang làm", "Đang làm"), ("→ Cần làm", "Cần làm")]:
        P.tap(driver, L.text_contains(b))
        assert P.visible(driver, L.text_any(badge), 8), f"Lỗi chuyển sang {badge}"
    _scroll_down(driver)
    assert P.visible(driver, L.text_contains("Đang làm → Cần làm"), 8), "Lịch sử thiếu dòng cuối"

@pytest.mark.zephyr("WF-15")
def test_wf15_stat_counters_update(driver):
    """[WF-15] Ô thống kê cập nhật sau khi chuyển trạng thái."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("WF15")
    _create_assigned_task(driver, t, assign_a=False)
    todo1, doing1 = _stat_count(driver, "Cần làm"), _stat_count(driver, "Đang làm")
    P.open_task(driver, t); P.tap(driver, L.text_contains("→ Đang làm")); P.tap(driver, P.BACK)
    assert P.visible(driver, L.HOME_MARKER, 15)
    todo2, doing2 = _stat_count(driver, "Cần làm"), _stat_count(driver, "Đang làm")
    assert todo2 == todo1 - 1 and doing2 == doing1 + 1, f"Sai thống kê ({todo1}->{todo2}, {doing1}->{doing2})"

@pytest.mark.zephyr("WF-16")
def test_wf16_member_cannot_see_others_tasks(driver):
    """[WF-16] Thành viên không thấy việc của người khác."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    other = P.unique("Việc mẫu 7")
    _create_assigned_task(driver, other, assign_a=False)
    P.tap(driver, L.BTN_LOGOUT)
    P.login(driver, MEM_EMAIL, MEM_PASS)
    _wait_loaded(driver)
    P.type_into(driver, L.edit(1), other)
    assert not P.visible(driver, P.task_row(other), 5), "Thành viên vẫn thấy việc của người khác"

@pytest.mark.zephyr("WF-17")
def test_wf17_manager_delete_task_confirm(driver):
    """[WF-17] Quản lý xoá việc sau khi xác nhận."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("Việc cần xoá")
    _create_assigned_task(driver, t, assign_a=False)
    todo1 = _stat_count(driver, "Cần làm")
    P.open_task(driver, t); _scroll_down(driver); P.tap(driver, L.text_contains("Xoá công việc"))
    assert P.visible(driver, L.text_contains("Hành động này không thể hoàn tác"), 8), "Thiếu cảnh báo xoá"
    P.tap(driver, L.BTN_CONFIRM)
    assert P.logged_in(driver, 15) and _stat_count(driver, "Cần làm") == todo1 - 1, "Xoá thất bại hoặc thống kê không giảm"

@pytest.mark.zephyr("WF-18")
def test_wf18_manager_cancel_delete(driver):
    """[WF-18] Quản lý huỷ thao tác xoá."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("WF18")
    _create_assigned_task(driver, t, assign_a=False)
    P.open_task(driver, t); _scroll_down(driver); P.tap(driver, L.text_contains("Xoá công việc"))
    P.tap(driver, (AppiumBy.ID, "android:id/button2"))
    assert P.visible(driver, P.task_row(t), 8), "Huỷ xoá nhưng không giữ nguyên màn chi tiết"

@pytest.mark.zephyr("WF-19")
def test_wf19_manager_sees_all_tasks(driver):
    """[WF-19] Quản lý xem được việc của mọi thành viên."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    ta, tu = P.unique("WF19A"), P.unique("WF19U")
    _create_assigned_task(driver, ta, assign_a=True)
    _create_assigned_task(driver, tu, assign_a=False)
    assert P.visible(driver, P.task_row(ta), 10) and P.visible(driver, P.task_row(tu), 10), "Quản lý không thấy đủ việc"

@pytest.mark.zephyr("WF-20")
def test_wf20_delete_task_with_history_noti(driver):
    """[WF-20] Xoá việc đã có lịch sử và thông báo."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("WF20")
    _create_assigned_task(driver, t, assign_a=True)
    P.open_task(driver, t); P.tap(driver, L.text_contains("→ Đang làm"))
    _scroll_down(driver); P.tap(driver, L.text_contains("Xoá công việc")); P.tap(driver, L.BTN_CONFIRM)
    assert P.logged_in(driver, 15), "Lỗi khi xoá việc đã có lịch sử"

@pytest.mark.zephyr("WF-16")
def test_wf16_member_cannot_see_others_tasks(driver):
    """[WF-16] Thành viên không thấy việc của người khác."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    other = P.unique("Việc mẫu 7")
    _create_assigned_task(driver, other, assign_a=False)
    P.tap(driver, L.BTN_LOGOUT)
    P.login(driver, MEM_EMAIL, MEM_PASS)
    _wait_loaded(driver)
    P.type_into(driver, L.edit(1), other)
    assert not P.visible(driver, P.task_row(other), 5), "Thành viên vẫn thấy việc của người khác"

@pytest.mark.zephyr("WF-17")
def test_wf17_manager_delete_task_confirm(driver):
    """[WF-17] Quản lý xoá việc sau khi xác nhận."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("Việc cần xoá")
    _create_assigned_task(driver, t, assign_a=False)
    todo1 = _stat_count(driver, "Cần làm")
    P.open_task(driver, t); _scroll_down(driver); P.tap(driver, L.text_contains("Xoá công việc"))
    assert P.visible(driver, L.text_contains("Hành động này không thể hoàn tác"), 8), "Thiếu cảnh báo xoá"
    P.tap(driver, L.BTN_CONFIRM)
    assert P.logged_in(driver, 15) and _stat_count(driver, "Cần làm") == todo1 - 1, "Xoá thất bại hoặc thống kê không giảm"

@pytest.mark.zephyr("WF-18")
def test_wf18_manager_cancel_delete(driver):
    """[WF-18] Quản lý huỷ thao tác xoá."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("WF18")
    _create_assigned_task(driver, t, assign_a=False)
    P.open_task(driver, t); _scroll_down(driver); P.tap(driver, L.text_contains("Xoá công việc"))
    P.tap(driver, (AppiumBy.ID, "android:id/button2"))
    assert P.visible(driver, P.task_row(t), 8), "Huỷ xoá nhưng không giữ nguyên màn chi tiết"

@pytest.mark.zephyr("WF-19")
def test_wf19_manager_sees_all_tasks(driver):
    """[WF-19] Quản lý xem được việc của mọi thành viên."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    ta, tu = P.unique("WF19A"), P.unique("WF19U")
    _create_assigned_task(driver, ta, assign_a=True)
    _create_assigned_task(driver, tu, assign_a=False)
    assert P.visible(driver, P.task_row(ta), 10) and P.visible(driver, P.task_row(tu), 10), "Quản lý không thấy đủ việc"

@pytest.mark.zephyr("WF-20")
def test_wf20_delete_task_with_history_noti(driver):
    """[WF-20] Xoá việc đã có lịch sử và thông báo."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("WF20")
    _create_assigned_task(driver, t, assign_a=True)
    P.open_task(driver, t); P.tap(driver, L.text_contains("→ Đang làm"))
    _scroll_down(driver); P.tap(driver, L.text_contains("Xoá công việc")); P.tap(driver, L.BTN_CONFIRM)
    assert P.logged_in(driver, 15), "Lỗi khi xoá việc đã có lịch sử"

@pytest.mark.zephyr("WF-16")
def test_wf16_member_cannot_see_others_tasks(driver):
    """[WF-16] Thành viên không thấy việc của người khác."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    other = P.unique("Việc mẫu 7")
    _create_assigned_task(driver, other, assign_a=False)
    P.tap(driver, L.BTN_LOGOUT)
    P.login(driver, MEM_EMAIL, MEM_PASS)
    _wait_loaded(driver)
    P.type_into(driver, L.edit(1), other)
    assert not P.visible(driver, P.task_row(other), 5), "Thành viên vẫn thấy việc của người khác"

@pytest.mark.zephyr("WF-17")
def test_wf17_manager_delete_task_confirm(driver):
    """[WF-17] Quản lý xoá việc sau khi xác nhận."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("Việc cần xoá")
    _create_assigned_task(driver, t, assign_a=False)
    todo1 = _stat_count(driver, "Cần làm")
    P.open_task(driver, t); _scroll_down(driver); P.tap(driver, L.text_contains("Xoá công việc"))
    assert P.visible(driver, L.text_contains("Hành động này không thể hoàn tác"), 8), "Thiếu cảnh báo xoá"
    P.tap(driver, L.BTN_CONFIRM)
    assert P.logged_in(driver, 15) and _stat_count(driver, "Cần làm") == todo1 - 1, "Xoá thất bại hoặc thống kê không giảm"

@pytest.mark.zephyr("WF-18")
def test_wf18_manager_cancel_delete(driver):
    """[WF-18] Quản lý huỷ thao tác xoá."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("WF18")
    _create_assigned_task(driver, t, assign_a=False)
    P.open_task(driver, t); _scroll_down(driver); P.tap(driver, L.text_contains("Xoá công việc"))
    P.tap(driver, (AppiumBy.ID, "android:id/button2"))
    assert P.visible(driver, P.task_row(t), 8), "Huỷ xoá nhưng không giữ nguyên màn chi tiết"

@pytest.mark.zephyr("WF-19")
def test_wf19_manager_sees_all_tasks(driver):
    """[WF-19] Quản lý xem được việc của mọi thành viên."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    ta, tu = P.unique("WF19A"), P.unique("WF19U")
    _create_assigned_task(driver, ta, assign_a=True)
    _create_assigned_task(driver, tu, assign_a=False)
    assert P.visible(driver, P.task_row(ta), 10) and P.visible(driver, P.task_row(tu), 10), "Quản lý không thấy đủ việc"

@pytest.mark.zephyr("WF-20")
def test_wf20_delete_task_with_history_noti(driver):
    """[WF-20] Xoá việc đã có lịch sử và thông báo."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("WF20")
    _create_assigned_task(driver, t, assign_a=True)
    P.open_task(driver, t); P.tap(driver, L.text_contains("→ Đang làm"))
    _scroll_down(driver); P.tap(driver, L.text_contains("Xoá công việc")); P.tap(driver, L.BTN_CONFIRM)
    assert P.logged_in(driver, 15), "Lỗi khi xoá việc đã có lịch sử"
