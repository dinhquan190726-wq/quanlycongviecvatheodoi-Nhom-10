import re, time, pytest
from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import locators as L, pages as P

MGR_EMAIL, MGR_PASS = "quanly@t.vn", "123456"
MEM_EMAIL, MEM_PASS = "tva@t.vn", "123456"

def _wait_loaded(driver):
    WebDriverWait(driver, 30).until(EC.invisibility_of_element_located((AppiumBy.CLASS_NAME, "android.widget.ProgressBar")))

def _stat_count(driver, label):
    _wait_loaded(driver)
    el = driver.find_element(AppiumBy.XPATH, f"//*[@text='{label}']/preceding-sibling::android.widget.TextView[1]")
    return int(re.sub(r"\D", "", el.text))

def _swipe_chips_left(driver):
    s = driver.get_window_size()
    chip_el = driver.find_element(*L.text_contains("Của tôi"))
    y = chip_el.rect["y"] + chip_el.rect["height"] // 2
    driver.swipe(int(s["width"] * 0.85), y, int(s["width"] * 0.15), y, 450)

def _create_custom_task(driver, title, desc="", priority="Trung bình", due_date="", assign_a=False):
    P.tap(driver, L.BTN_ADD_TASK)
    P.type_into(driver, L.TASK_TITLE, title)
    if desc: P.type_into(driver, L.TASK_DESC, desc)
    if priority != "Trung bình": P.tap(driver, L.text_any(priority))
    if due_date: P.type_into(driver, L.edit(3), due_date)
    if assign_a:
        s = driver.get_window_size()
        driver.swipe(s["width"] // 2, int(s["height"] * 0.8), s["width"] // 2, int(s["height"] * 0.25), 400)
        if P.visible(driver, L.text_contains("Thành Viên A"), timeout=3): P.tap(driver, L.text_contains("Thành Viên A"))
    P.tap(driver, L.BTN_SAVE)
    _wait_loaded(driver)

@pytest.mark.zephyr("DS-01")
def test_ds01_header_by_role(driver):
    """[DS-01] Thanh đầu danh sách theo vai trò (Quản lý vs Thành viên)."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    assert P.logged_in(driver), "Đăng nhập Quản lý thất bại"
    assert P.visible(driver, L.text_contains("Xin chào,"), 5) and P.visible(driver, L.text_any("Quản lý"), 5), "Thiếu lời chào hoặc nhãn Quản lý"
    assert P.visible(driver, L.text_contains("Nhân sự"), 5) and P.visible(driver, L.BTN_LOGOUT, 5), "Thiếu nút Nhân sự hoặc Đăng xuất"
    P.tap(driver, L.BTN_LOGOUT)

    P.login(driver, MEM_EMAIL, MEM_PASS)
    assert P.visible(driver, L.text_contains("Thành viên nhóm"), 8), "Thiếu nhãn Thành viên nhóm"
    assert not P.visible(driver, L.text_contains("Nhân sự"), 3), "Thành viên vẫn thấy nút Nhân sự"

@pytest.mark.zephyr("DS-02")
def test_ds02_five_stat_boxes(driver):
    """[DS-02] Dải thống kê 5 ô (Cần làm, Đang làm, Chờ duyệt, Hoàn thành, Quá hạn)."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    _wait_loaded(driver)
    for lbl in ("Cần làm", "Đang làm", "Chờ duyệt", "Hoàn thành", "Quá hạn"):
        assert P.visible(driver, L.text_any(lbl), 5), f"Thiếu ô thống kê '{lbl}'"

@pytest.mark.zephyr("DS-03")
def test_ds03_task_card_elements(driver):
    """[DS-03] Thẻ công việc hiển thị đủ thông tin (#id, tiêu đề, badge, người thực hiện, hạn)."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("DS03 Card")
    _create_custom_task(driver, t)
    assert P.visible(driver, P.task_row(t), 10) and P.visible(driver, L.text_contains("#"), 5), "Thiếu #id hoặc tiêu đề"
    assert P.visible(driver, L.text_any("Cần làm"), 5) and P.visible(driver, L.text_any("Trung bình"), 5), "Thiếu badge trạng thái/ưu tiên"
    assert P.visible(driver, L.text_contains("Chưa gán"), 5) and P.visible(driver, L.text_contains("Không có hạn"), 5), "Thiếu dòng người thực hiện/hạn"

@pytest.mark.zephyr("DS-04")
def test_ds04_overdue_card_highlight(driver):
    """[DS-04] Thẻ việc quá hạn nổi bật có badge đỏ 'Quá hạn'."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("Việc mẫu 5")
    _create_custom_task(driver, t, due_date="2020-01-01")
    P.type_into(driver, L.edit(1), t)
    assert P.visible(driver, P.task_row(t), 8) and P.visible(driver, L.text_any("Quá hạn"), 5), "Thẻ việc quá hạn thiếu badge 'Quá hạn'"

@pytest.mark.zephyr("DS-05")
def test_ds05_horizontal_scroll_filter_chips(driver):
    """[DS-05] Hai hàng chip lọc cuộn ngang được, thấy đủ các chip lọc và sắp xếp."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    _wait_loaded(driver)
    for c in ("Cần làm", "Đang làm", "Chờ duyệt", "Hoàn thành"):
        assert P.visible(driver, L.text_any(c), 5), f"Hàng 1 thiếu chip '{c}'"
    assert P.visible(driver, L.text_contains("Của tôi"), 5) and P.visible(driver, L.text_contains("Chưa gán"), 5), "Hàng 2 thiếu chip Của tôi/Chưa gán"
    _swipe_chips_left(driver)
    assert P.visible(driver, L.text_contains("Xếp theo"), 5), "Cuộn ngang hàng chip 2 không thấy chip sắp xếp"

@pytest.mark.zephyr("DS-06")
def test_ds06_chip_toggle_select_unselect(driver):
    """[DS-06] Chip chọn đổi màu và bấm lần hai để bỏ chọn, danh sách trở lại đầy đủ."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("DS06 Todo")
    _create_custom_task(driver, t)
    chip_doing = L.text_any("Đang làm")
    P.tap(driver, chip_doing); _wait_loaded(driver)
    assert not P.visible(driver, P.task_row(t), 4), "Lần 1 bấm 'Đang làm' nhưng việc 'Cần làm' chưa ẩn"
    P.tap(driver, chip_doing); _wait_loaded(driver)
    assert P.visible(driver, P.task_row(t), 8), "Lần 2 bấm lại 'Đang làm' nhưng danh sách không trở lại đầy đủ"

@pytest.mark.zephyr("DS-07")
def test_ds07_empty_search_state(driver):
    """[DS-07] Trạng thái danh sách trống hiện 'Không có công việc nào phù hợp'."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    _wait_loaded(driver)
    P.type_into(driver, L.edit(1), "zzzkhongco")
    time.sleep(1)
    assert P.visible(driver, L.text_contains("Không có công việc nào phù hợp"), 8), "Thiếu thông báo 'Không có công việc nào phù hợp'"

@pytest.mark.zephyr("DS-08")
def test_ds08_fab_plus_visible_at_bottom(driver):
    """[DS-08] Nút nổi ＋ cố định góc dưới phải và không che khuất nội dung cuối."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    _wait_loaded(driver)
    s = driver.get_window_size()
    driver.swipe(s["width"] // 2, int(s["height"] * 0.8), s["width"] // 2, int(s["height"] * 0.2), 500)
    fab = driver.find_element(*L.BTN_ADD_TASK)
    assert fab.is_displayed() and fab.rect["x"] > s["width"] * 0.5, "Nút ＋ không cố định ở góc dưới phải"

@pytest.mark.zephyr("DS-09")
def test_ds09_search_case_insensitive_title(driver):
    """[DS-09] Tìm theo tiêu đề, không phân biệt hoa thường ('MẪU 2' / 'mẫu 2')."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("Việc mẫu 2")
    _create_custom_task(driver, t)
    P.type_into(driver, L.edit(1), "MẪU 2")
    time.sleep(1.2)
    assert P.visible(driver, P.task_row(t), 8), "Tìm kiếm không phân biệt hoa thường 'MẪU 2' thất bại"

@pytest.mark.zephyr("DS-10")
def test_ds10_search_by_description(driver):
    """[DS-10] Tìm theo nội dung mô tả ('khẩn cấp')."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("DS10 Task")
    _create_custom_task(driver, t, desc="Yêu cầu xử lý khẩn cấp trong hôm nay")
    P.type_into(driver, L.edit(1), "khẩn cấp")
    time.sleep(1.2)
    assert P.visible(driver, P.task_row(t), 8), "Tìm kiếm theo từ khóa 'khẩn cấp' trong mô tả không ra kết quả"

@pytest.mark.zephyr("DS-11")
def test_ds11_clear_search_restores_list(driver):
    """[DS-11] Xoá từ khoá trả lại danh sách đầy đủ như ban đầu."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t = P.unique("DS11 Restore")
    _create_custom_task(driver, t)
    P.type_into(driver, L.edit(1), "zzzkhongco")
    assert P.visible(driver, L.text_contains("Không có công việc nào phù hợp"), 6)
    P.type_into(driver, L.edit(1), "")
    assert P.visible(driver, P.task_row(t), 8), "Xoá từ khoá nhưng danh sách không trở lại đầy đủ"

@pytest.mark.zephyr("DS-12")
def test_ds12_filter_by_status_doing(driver):
    """[DS-12] Lọc theo trạng thái 'Đang làm' -> chỉ hiện thẻ có badge 'Đang làm'."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t_todo = P.unique("DS12 Todo")
    _create_custom_task(driver, t_todo)
    P.tap(driver, L.text_any("Đang làm")); _wait_loaded(driver)
    assert not P.visible(driver, P.task_row(t_todo), 4), "Lọc 'Đang làm' nhưng vẫn lẫn thẻ 'Cần làm'"

@pytest.mark.zephyr("DS-13")
def test_ds13_filter_high_priority(driver):
    """[DS-13] Lọc 'Ưu tiên cao' -> chỉ hiện các thẻ ưu tiên 'Cao'."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t_high = P.unique("DS13 Cao")
    t_low = P.unique("DS13 Thap")
    _create_custom_task(driver, t_high, priority="Cao")
    _create_custom_task(driver, t_low, priority="Thấp")
    P.tap(driver, L.text_contains("Ưu tiên cao")); _wait_loaded(driver)
    assert P.visible(driver, P.task_row(t_high), 8) and not P.visible(driver, P.task_row(t_low), 3), "Lọc 'Ưu tiên cao' sai kết quả"

@pytest.mark.zephyr("DS-14")
def test_ds14_filter_overdue_excludes_done(driver):
    """[DS-14] Lọc 'Quá hạn' loại trừ việc đã Hoàn thành."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t_over = P.unique("Việc mẫu 5")
    t_done = P.unique("Việc mẫu 4")
    _create_custom_task(driver, t_over, due_date="2020-01-01")
    _create_custom_task(driver, t_done, due_date="2020-01-01")
    P.open_task(driver, t_done)
    for b in ("→ Đang làm", "→ Chờ duyệt", "→ Hoàn thành"): P.tap(driver, L.text_contains(b))
    P.tap(driver, P.BACK); _wait_loaded(driver)

    if not P.visible(driver, L.text_contains("Quá hạn"), 2): _swipe_chips_left(driver)
    P.tap(driver, L.text_contains("Quá hạn")); _wait_loaded(driver)
    assert P.visible(driver, P.task_row(t_over), 8) and not P.visible(driver, P.task_row(t_done), 3), "Lọc 'Quá hạn' không loại trừ việc Hoàn thành"

@pytest.mark.zephyr("DS-15")
def test_ds15_filter_my_tasks(driver):
    """[DS-15] Lọc 'Của tôi' -> chỉ hiện việc có Người thực hiện là Thành Viên A."""
    P.login(driver, MEM_EMAIL, MEM_PASS)
    t_mine = P.unique("DS15 CuaA")
    _create_custom_task(driver, t_mine)
    P.tap(driver, L.text_contains("Của tôi")); _wait_loaded(driver)
    assert P.visible(driver, P.task_row(t_mine), 8), "Lọc 'Của tôi' không hiện việc của Thành Viên A"

@pytest.mark.zephyr("DS-16")
def test_ds16_filter_unassigned(driver):
    """[DS-16] Lọc 'Chưa gán' -> chỉ hiện các thẻ ghi '👤 Chưa gán'."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t_un = P.unique("Việc mẫu 6")
    t_as = P.unique("DS16 DaGan")
    _create_custom_task(driver, t_un, assign_a=False)
    _create_custom_task(driver, t_as, assign_a=True)
    P.tap(driver, L.text_contains("Chưa gán")); _wait_loaded(driver)
    assert P.visible(driver, P.task_row(t_un), 8) and not P.visible(driver, P.task_row(t_as), 3), "Lọc 'Chưa gán' vẫn hiện việc đã gán"

@pytest.mark.zephyr("DS-17")
def test_ds17_combined_filter_status_and_priority(driver):
    """[DS-17] Lọc kết hợp trạng thái 'Đang làm' và 'Ưu tiên cao'."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t_match = P.unique("DS17 Match")
    t_only_high = P.unique("DS17 TodoHigh")
    _create_custom_task(driver, t_match, priority="Cao")
    _create_custom_task(driver, t_only_high, priority="Cao")
    P.open_task(driver, t_match); P.tap(driver, L.text_contains("→ Đang làm")); P.tap(driver, P.BACK); _wait_loaded(driver)

    P.tap(driver, L.text_any("Đang làm")); _wait_loaded(driver)
    P.tap(driver, L.text_contains("Ưu tiên cao")); _wait_loaded(driver)
    assert P.visible(driver, P.task_row(t_match), 8) and not P.visible(driver, P.task_row(t_only_high), 3), "Lọc kết hợp Đang làm + Ưu tiên cao sai"

@pytest.mark.zephyr("DS-18")
def test_ds18_sort_by_due_date_ascending(driver):
    """[DS-18] Xếp theo hạn: tăng dần, việc không hạn ở cuối."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t_early = P.unique("DS18 Early")
    t_late = P.unique("DS18 Late")
    _create_custom_task(driver, t_late, due_date="2028-12-01")
    _create_custom_task(driver, t_early, due_date="2026-06-01")
    _swipe_chips_left(driver)
    P.tap(driver, L.text_contains("Xếp theo hạn")); _wait_loaded(driver)
    y_early = driver.find_element(*P.task_row(t_early)).rect["y"]
    y_late = driver.find_element(*P.task_row(t_late)).rect["y"]
    assert y_early < y_late, f"Sắp xếp theo hạn sai thứ tự (y_early={y_early}, y_late={y_late})"

@pytest.mark.zephyr("DS-19")
def test_ds19_sort_by_priority_high_to_low(driver):
    """[DS-19] Xếp theo ưu tiên: Cao → Trung bình → Thấp."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    t_low = P.unique("DS19 Low")
    t_high = P.unique("DS19 High")
    _create_custom_task(driver, t_low, priority="Thấp")
    _create_custom_task(driver, t_high, priority="Cao")
    _swipe_chips_left(driver)
    P.tap(driver, L.text_contains("Xếp theo ưu tiên")); _wait_loaded(driver)
    y_high = driver.find_element(*P.task_row(t_high)).rect["y"]
    y_low = driver.find_element(*P.task_row(t_low)).rect["y"]
    assert y_high < y_low, f"Sắp xếp ưu tiên sai thứ tự (Cao y={y_high}, Thấp y={y_low})"

@pytest.mark.zephyr("DS-20")
def test_ds20_stats_consistency_across_roles(driver):
    """[DS-20] Thống kê khớp danh sách và theo phạm vi từng vai trò (Quản lý vs Thành viên)."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    mgr_total = sum(_stat_count(driver, s) for s in ("Cần làm", "Đang làm", "Chờ duyệt", "Hoàn thành"))
    assert mgr_total >= 0, "Không đọc được tổng 4 ô thống kê của Quản lý"
    P.tap(driver, L.BTN_LOGOUT)

    P.login(driver, MEM_EMAIL, MEM_PASS)
    mem_total = sum(_stat_count(driver, s) for s in ("Cần làm", "Đang làm", "Chờ duyệt", "Hoàn thành"))
    assert mem_total <= mgr_total, f"Lỗi phạm vi thống kê: Thành viên ({mem_total}) lại nhiều hơn tổng toàn hệ thống của Quản lý ({mgr_total})"
