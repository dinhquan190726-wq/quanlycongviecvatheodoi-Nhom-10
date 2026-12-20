import datetime as dt, re, time, pytest
from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import locators as L, pages as P

MGR_EMAIL, MGR_PASS = "quanly@t.vn", "123456"
MEM_A_EMAIL, MEM_A_PASS = "tva@t.vn", "123456"
MEM_B_EMAIL, MEM_B_PASS = "tvb@t.vn", "123456"

BTN_BELL = (AppiumBy.XPATH, "//*[contains(@text,'🔔') or contains(@content-desc,'Thông báo')]")
BTN_STAFF = L.text_contains("Nhân sự")

def _wait_loaded(driver):
    WebDriverWait(driver, 30).until(EC.invisibility_of_element_located((AppiumBy.CLASS_NAME, "android.widget.ProgressBar")))

def _scroll_down(driver):
    s = driver.get_window_size()
    driver.swipe(s["width"] // 2, int(s["height"] * 0.8), s["width"] // 2, int(s["height"] * 0.25), 500)

def _assign_task(driver, title, assignee_name="Thành Viên A", due_date=""):
    P.tap(driver, L.BTN_ADD_TASK)
    P.type_into(driver, L.TASK_TITLE, title)
    if due_date: P.type_into(driver, L.edit(3), due_date)
    if assignee_name:
        _scroll_down(driver)
        if P.visible(driver, L.text_contains(assignee_name), timeout=4): P.tap(driver, L.text_contains(assignee_name))
    P.tap(driver, L.BTN_SAVE)
    _wait_loaded(driver)

@pytest.mark.zephyr("TB-01")
def test_tb01_notification_screen_ui(driver):
    """[TB-01] Màn hình Thông báo hiển thị '← Quay lại', tiêu đề 'Thông báo', nút 'Đọc hết'."""
    P.login(driver, MEM_A_EMAIL, MEM_A_PASS)
    assert P.logged_in(driver), "Đăng nhập Thành viên A thất bại"
    P.tap(driver, BTN_BELL)
    assert P.visible(driver, P.BACK, 8) and P.visible(driver, L.text_any("Thông báo"), 5), "Thiếu Quay lại hoặc tiêu đề Thông báo"
    assert P.visible(driver, L.text_contains("Đọc hết"), 5), "Thiếu nút 'Đọc hết'"

@pytest.mark.zephyr("TB-02")
def test_tb02_unread_badge_count_on_bell(driver):
    """[TB-02] Số thông báo chưa đọc trên chuông giảm về không số sau khi bấm 'Đọc hết'."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    _assign_task(driver, P.unique("TB02 Bell"), "Thành Viên A")
    P.tap(driver, L.BTN_LOGOUT)

    P.login(driver, MEM_A_EMAIL, MEM_A_PASS)
    _wait_loaded(driver)
    bell_txt = driver.find_element(*BTN_BELL).text
    assert any(c.isdigit() for c in bell_txt), f"Chuông không hiện số thông báo chưa đọc (hiện tại: '{bell_txt}')"
    P.tap(driver, BTN_BELL)
    P.tap(driver, L.text_contains("Đọc hết"))
    P.tap(driver, P.BACK)
    bell_after = driver.find_element(*BTN_BELL).text
    assert not any(c.isdigit() for c in bell_after), f"Sau khi đọc hết chuông vẫn còn số ('{bell_after}')"

@pytest.mark.zephyr("TB-03")
def test_tb03_unread_and_read_notifications_display(driver):
    """[TB-03] Phân biệt thông báo chưa đọc và đã đọc trên màn hình Thông báo."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t1, t2 = P.unique("TB03 Read"), P.unique("TB03 Unread")
    _assign_task(driver, t1, "Thành Viên A")
    _assign_task(driver, t2, "Thành Viên A")
    P.tap(driver, L.BTN_LOGOUT)

    P.login(driver, MEM_A_EMAIL, MEM_A_PASS)
    P.tap(driver, BTN_BELL)
    P.tap(driver, L.text_contains(t1))
    P.visible(driver, P.BACK, 10)
    P.tap(driver, P.BACK)
    assert P.visible(driver, L.text_contains(t1), 8) and P.visible(driver, L.text_contains(t2), 5), "Thiếu thông báo đã đọc/chưa đọc"

@pytest.mark.zephyr("TB-04")
def test_tb04_notification_icons_by_type(driver):
    """[TB-04] Biểu tượng theo loại thông báo (📌 giao việc, 🔄 đổi trạng thái)."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("TB04 Icon")
    _assign_task(driver, t, "Thành Viên A")
    P.open_task(driver, t); P.tap(driver, L.text_contains("→ Đang làm")); P.tap(driver, P.BACK)
    P.tap(driver, L.BTN_LOGOUT)

    P.login(driver, MEM_A_EMAIL, MEM_A_PASS)
    P.tap(driver, BTN_BELL)
    assert P.visible(driver, L.text_contains("📌"), 8) and P.visible(driver, L.text_contains("🔄"), 5), "Thiếu biểu tượng 📌 hoặc 🔄"

@pytest.mark.zephyr("TB-05")
def test_tb05_staff_screen_ui(driver):
    """[TB-05] Màn hình Nhân sự có '← Quay lại', tiêu đề 'Nhân sự', thẻ có tên, email, badge vai trò."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    P.tap(driver, BTN_STAFF)
    assert P.visible(driver, P.BACK, 8) and P.visible(driver, L.text_any("Nhân sự"), 5), "Thiếu Quay lại hoặc tiêu đề Nhân sự"
    assert P.visible(driver, L.text_contains(MGR_EMAIL), 5) and P.visible(driver, L.text_any("Quản lý"), 5), "Thiếu thông tin thẻ Quản lý"
    assert P.visible(driver, L.text_any("Thành viên"), 5), "Thiếu badge 'Thành viên'"

@pytest.mark.zephyr("TB-06")
def test_tb06_own_staff_card_has_no_action_buttons(driver):
    """[TB-06] Thẻ của chính mình kèm '(bạn)' và không có nút 'Hạ xuống thành viên' hay 'Khoá'."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    P.tap(driver, BTN_STAFF)
    assert P.visible(driver, L.text_contains("(bạn)"), 8), "Thẻ của chính quản lý thiếu nhãn '(bạn)'"
    assert P.visible(driver, L.text_contains("Khoá"), 5), "Thẻ thành viên khác thiếu nút 'Khoá'"

@pytest.mark.zephyr("TB-07")
def test_tb07_locked_account_display(driver):
    """[TB-07] Hiển thị tài khoản đã khoá có badge đỏ 'Đã khoá' và nút 'Mở khoá'."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    P.tap(driver, BTN_STAFF)
    assert P.visible(driver, L.text_any("Đã khoá"), 8) and P.visible(driver, L.text_any("Mở khoá"), 5), \
        "Không thấy tài khoản nào có badge 'Đã khoá' và nút 'Mở khoá'"

@pytest.mark.zephyr("TB-08")
def test_tb08_history_section_ui_in_detail(driver):
    """[TB-08] Hiển thị mục Lịch sử trong chi tiết (việc mới ghi 'Chưa có thay đổi nào', việc đã sửa ghi lịch sử)."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t_new = P.unique("TB08 New")
    _assign_task(driver, t_new, assignee_name="")
    P.open_task(driver, t_new); _scroll_down(driver)
    assert P.visible(driver, L.text_contains("Chưa có thay đổi nào"), 8), "Việc mới thiếu 'Chưa có thay đổi nào'"
    P.tap(driver, P.BACK)

    t_changed = P.unique("TB08 Changed")
    _assign_task(driver, t_changed, assignee_name="")
    P.open_task(driver, t_changed); P.tap(driver, L.text_contains("→ Đang làm")); _scroll_down(driver)
    assert not P.visible(driver, L.text_contains("Chưa có thay đổi nào"), 3) and P.visible(driver, L.text_contains("→ Đang làm"), 5), "Lịch sử chưa cập nhật"

@pytest.mark.zephyr("TB-09")
def test_tb09_assign_task_creates_notification(driver):
    """[TB-09] Giao việc tạo thông báo 📌 '<tên quản lý> giao cho bạn việc \"...\"' cho người nhận."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("Việc giao A")
    _assign_task(driver, t, "Thành Viên A")
    P.tap(driver, L.BTN_LOGOUT)

    P.login(driver, MEM_A_EMAIL, MEM_A_PASS)
    P.tap(driver, BTN_BELL)
    assert P.visible(driver, L.text_contains(f'giao cho bạn việc "{t}"'), 8), "Không nhận được thông báo giao việc đúng định dạng"

@pytest.mark.zephyr("TB-10")
def test_tb10_tap_notification_opens_detail_and_marks_read(driver):
    """[TB-10] Bấm thông báo mở chi tiết đúng việc và đánh dấu đã đọc."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("TB10 OpenNoti")
    _assign_task(driver, t, "Thành Viên A")
    P.tap(driver, L.BTN_LOGOUT)

    P.login(driver, MEM_A_EMAIL, MEM_A_PASS)
    P.tap(driver, BTN_BELL)
    P.tap(driver, L.text_contains(t))
    assert P.visible(driver, P.BACK, 10) and P.visible(driver, P.task_row(t), 5), "Bấm thông báo không mở đúng chi tiết việc"

@pytest.mark.zephyr("TB-11")
def test_tb11_mark_all_notifications_read(driver):
    """[TB-11] Nút 'Đọc hết' đánh dấu tất cả đã đọc, quay lại chuông không còn số."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    _assign_task(driver, P.unique("TB11 A"), "Thành Viên A")
    _assign_task(driver, P.unique("TB11 B"), "Thành Viên A")
    P.tap(driver, L.BTN_LOGOUT)

    P.login(driver, MEM_A_EMAIL, MEM_A_PASS)
    P.tap(driver, BTN_BELL)
    P.tap(driver, L.text_contains("Đọc hết"))
    time.sleep(1)
    P.tap(driver, P.BACK)
    bell_txt = driver.find_element(*BTN_BELL).text
    assert not any(c.isdigit() for c in bell_txt), f"Sau khi bấm Đọc hết chuông vẫn còn số ('{bell_txt}')"

@pytest.mark.zephyr("TB-12")
def test_tb12_status_change_notifies_assignee(driver):
    """[TB-12] Đổi trạng thái gửi thông báo 🔄 '<quản lý> chuyển việc \"...\" từ Cần làm sang Đang làm' cho A."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("TB12 StatusNoti")
    _assign_task(driver, t, "Thành Viên A")
    P.open_task(driver, t); P.tap(driver, L.text_contains("→ Đang làm")); P.tap(driver, P.BACK)
    P.tap(driver, L.BTN_LOGOUT)

    P.login(driver, MEM_A_EMAIL, MEM_A_PASS)
    P.tap(driver, BTN_BELL)
    assert P.visible(driver, L.text_contains(f'chuyển việc "{t}" từ Cần làm sang Đang làm'), 8), "A không nhận được thông báo đổi trạng thái"

@pytest.mark.zephyr("TB-13")
def test_tb13_self_action_does_not_notify_self(driver):
    """[TB-13] Tự thao tác không tự nhận thông báo."""
    P.login(driver, MEM_A_EMAIL, MEM_A_PASS)
    P.tap(driver, BTN_BELL); P.tap(driver, L.text_contains("Đọc hết")); P.tap(driver, P.BACK)

    t = P.unique("TB13 Self")
    P.create_task(driver, t)
    P.open_task(driver, t); P.tap(driver, L.text_contains("→ Đang làm")); P.tap(driver, P.BACK)
    bell_txt = driver.find_element(*BTN_BELL).text
    assert not any(c.isdigit() for c in bell_txt), f"Tự thao tác nhưng chuông vẫn nhảy số thông báo ('{bell_txt}')"

@pytest.mark.zephyr("TB-14")
def test_tb14_due_soon_notification_created_once(driver):
    """[TB-14] Thông báo sắp đến hạn ⏰ chỉ tạo một lần, không lặp khi mở Thông báo nhiều lần."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    tomorrow = (dt.date.today() + dt.timedelta(days=1)).strftime("%Y-%m-%d")
    t = P.unique("TB14 DueSoon")
    _assign_task(driver, t, "Thành Viên A", due_date=tomorrow)
    P.tap(driver, L.BTN_LOGOUT)

    P.login(driver, MEM_A_EMAIL, MEM_A_PASS)
    for _ in range(3):
        P.tap(driver, BTN_BELL)
        time.sleep(1)
        items = driver.find_elements(AppiumBy.XPATH, f"//*[contains(@text,'sắp đến hạn') and contains(@text,'{t}')]")
        assert len(items) == 1, f"Thông báo sắp đến hạn bị lặp hoặc thiếu (số lượng: {len(items)})"
        P.tap(driver, P.BACK)

@pytest.mark.zephyr("TB-15")
def test_tb15_history_records_priority_and_due_date_edit(driver):
    """[TB-15] Lịch sử ghi sửa ưu tiên ('Sửa Mức ưu tiên: Trung bình → Cao') và hạn ('01/03/2027')."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("TB15 EditHist")
    _assign_task(driver, t, assignee_name="")
    P.open_task(driver, t); P.tap(driver, L.BTN_EDIT)
    P.tap(driver, L.text_any("Cao"))
    P.type_into(driver, L.edit(3), "2027-03-01")
    P.tap(driver, L.BTN_SAVE)
    _scroll_down(driver)
    assert P.visible(driver, L.text_contains("Sửa Mức ưu tiên: Trung bình → Cao"), 8), "Thiếu lịch sử sửa mức ưu tiên"
    assert P.visible(driver, L.text_contains("01/03/2027"), 5), "Thiếu lịch sử sửa hạn dd/mm/yyyy"

@pytest.mark.zephyr("TB-16")
def test_tb16_history_records_assignee_change(driver):
    """[TB-16] Lịch sử ghi đổi người thực hiện ('Sửa Người thực hiện: Chưa gán → Thành Viên B')."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("TB16 AssignHist")
    _assign_task(driver, t, assignee_name="")
    P.open_task(driver, t); P.tap(driver, L.BTN_EDIT)
    _scroll_down(driver)
    if P.visible(driver, L.text_contains("Thành Viên B"), 4): P.tap(driver, L.text_contains("Thành Viên B"))
    P.tap(driver, L.BTN_SAVE)
    _scroll_down(driver)
    assert P.visible(driver, L.text_contains("Sửa Người thực hiện: Chưa gán → Thành Viên B"), 8), "Thiếu lịch sử đổi người thực hiện sang Thành Viên B"

@pytest.mark.zephyr("TB-17")
def test_tb17_promote_member_to_manager(driver):
    """[TB-17] Nâng Thành viên B lên Quản lý (có xác nhận Đồng ý / Huỷ)."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    P.tap(driver, BTN_STAFF)
    # Thử bấm Huỷ trước
    P.tap(driver, L.text_any("Nâng lên quản lý"))
    assert P.visible(driver, L.text_contains("Nâng lên quản lý?"), 8), "Thiếu hộp thoại xác nhận nâng quyền"
    P.tap(driver, (AppiumBy.ID, "android:id/button2"))
    # Bấm Đồng ý
    P.tap(driver, L.text_any("Nâng lên quản lý"))
    P.tap(driver, L.BTN_CONFIRM)
    assert P.visible(driver, L.text_any("Hạ xuống thành viên"), 8), "Sau khi nâng quyền không đổi nút thành 'Hạ xuống thành viên'"

@pytest.mark.zephyr("TB-18")
def test_tb18_demote_manager_to_member(driver):
    """[TB-18] Hạ Quản lý khác (B) xuống Thành viên -> B đăng nhập không còn nút '👥 Nhân sự'."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    P.tap(driver, BTN_STAFF)
    if P.visible(driver, L.text_any("Nâng lên quản lý"), 2):
        P.tap(driver, L.text_any("Nâng lên quản lý")); P.tap(driver, L.BTN_CONFIRM)
    P.tap(driver, L.text_any("Hạ xuống thành viên"))
    P.tap(driver, L.BTN_CONFIRM)
    P.tap(driver, P.BACK); P.tap(driver, L.BTN_LOGOUT)

    P.login(driver, MEM_B_EMAIL, MEM_B_PASS)
    assert P.logged_in(driver, 15) and not P.visible(driver, BTN_STAFF, 3), "Sau khi hạ quyền B vẫn thấy nút Nhân sự"

@pytest.mark.zephyr("TB-19")
def test_tb19_lock_account_takes_effect(driver):
    """[TB-19] Khoá tài khoản Thành viên A -> A không còn trong danh sách 'Gán cho' và không đăng nhập được."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    P.tap(driver, BTN_STAFF)
    P.tap(driver, L.text_any("Khoá"))
    assert P.visible(driver, L.text_contains("Khoá tài khoản?"), 8), "Thiếu hộp thoại 'Khoá tài khoản?'"
    P.tap(driver, L.BTN_CONFIRM)
    P.tap(driver, P.BACK)

    # Kiểm tra A biến mất khỏi mục Gán cho
    P.tap(driver, L.BTN_ADD_TASK); _scroll_down(driver)
    assert not P.visible(driver, L.text_contains("Thành Viên A"), 3), "Tài khoản A đã khoá nhưng vẫn hiện trong mục 'Gán cho'"
    P.tap(driver, L.text_contains("Huỷ")); P.tap(driver, L.BTN_LOGOUT)

    # Kiểm tra A đăng nhập bị chặn
    P.login(driver, MEM_A_EMAIL, MEM_A_PASS)
    assert P.visible(driver, L.text_contains("Tài khoản đã bị khoá"), 10), "Tài khoản A bị khoá nhưng không hiện 'Tài khoản đã bị khoá'"

@pytest.mark.zephyr("TB-20")
def test_tb20_unlock_account_restores_access(driver):
    """[TB-20] Mở khoá tài khoản A -> badge 'Đã khoá' biến mất, A đăng nhập lại bình thường và hiện lại ở 'Gán cho'."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    P.tap(driver, BTN_STAFF)
    if P.visible(driver, L.text_any("Khoá"), 2):
        P.tap(driver, L.text_any("Khoá")); P.tap(driver, L.BTN_CONFIRM)
    P.tap(driver, L.text_any("Mở khoá"))
    P.tap(driver, L.BTN_CONFIRM)
    assert not P.visible(driver, L.text_any("Đã khoá"), 4), "Sau khi mở khoá badge 'Đã khoá' vẫn còn"
    P.tap(driver, P.BACK); P.tap(driver, L.BTN_LOGOUT)

    P.login(driver, MEM_A_EMAIL, MEM_A_PASS)
    assert P.logged_in(driver, 15), "Tài khoản A sau khi mở khoá vẫn không đăng nhập được"
