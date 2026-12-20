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
    size = driver.get_window_size()
    driver.swipe(size["width"] // 2, int(size["height"] * 0.8), size["width"] // 2, int(size["height"] * 0.25), 500)

# =====================================================================
# PHẦN 1: GIAO DIỆN TẠO & SỬA CÔNG VIỆC (TK-01 -> TK-08)
# =====================================================================

@pytest.mark.zephyr("TK-01")
def test_tk01_new_task_screen_ui(driver):
    """[TK-01] Màn hình 'Công việc mới' hiển thị đủ trường (Tiêu đề, Mô tả, 3 chip ưu tiên, Hạn, nút Lưu, ← Huỷ)."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    assert P.logged_in(driver), "Đăng nhập tài khoản Quản lý (quanly@t.vn) thất bại"
    P.tap(driver, L.BTN_ADD_TASK)

    assert P.visible(driver, L.text_any("Công việc mới"), timeout=10), "Thiếu tiêu đề màn hình 'Công việc mới'"
    assert P.visible(driver, L.text_contains("Huỷ"), timeout=5), "Thiếu nút '← Huỷ'"
    assert P.visible(driver, L.text_contains("Tiêu đề"), timeout=5), "Thiếu nhãn 'Tiêu đề *'"
    assert P.visible(driver, L.text_contains("Mô tả"), timeout=5), "Thiếu nhãn 'Mô tả'"
    assert P.visible(driver, L.text_any("Thấp"), timeout=5) and P.visible(driver, L.text_any("Trung bình"), timeout=5) and P.visible(driver, L.text_any("Cao"), timeout=5), "Thiếu 3 chip 'Thấp / Trung bình / Cao'"
    assert P.visible(driver, L.text_contains("YYYY-MM-DD"), timeout=5), "Thiếu nhãn 'Hạn hoàn thành (YYYY-MM-DD)'"
    assert P.visible(driver, L.BTN_SAVE, timeout=5), "Thiếu nút 'Lưu'"

@pytest.mark.zephyr("TK-02")
def test_tk02_default_priority_medium(driver):
    """[TK-02] Ưu tiên mặc định là Trung bình."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    assert P.logged_in(driver), "Đăng nhập Quản lý thất bại"
    P.tap(driver, L.BTN_ADD_TASK)
    assert P.visible(driver, L.text_any("Trung bình"), timeout=10), "Không hiển thị chip 'Trung bình'"
    # Kiểm tra qua hành vi tạo nhanh: lưu không chọn ưu tiên -> mặc định hiển thị 'Trung bình'
    title = P.unique("TK02 Default")
    P.type_into(driver, L.TASK_TITLE, title)
    P.tap(driver, L.BTN_SAVE)
    _wait_loaded(driver)
    P.open_task(driver, title)
    assert P.visible(driver, L.text_contains("Trung bình"), timeout=8), "Ưu tiên mặc định không phải là 'Trung bình'"

@pytest.mark.zephyr("TK-03")
def test_tk03_select_priority_chips(driver):
    """[TK-03] Chọn chip ưu tiên: bấm lần lượt 'Thấp', 'Cao' -> mỗi lần chỉ chọn 1 chip và lưu đúng."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    assert P.logged_in(driver), "Đăng nhập Quản lý thất bại"
    P.tap(driver, L.BTN_ADD_TASK)
    P.wait(driver, L.TASK_TITLE)
    P.tap(driver, L.text_any("Thấp"))
    P.tap(driver, L.text_any("Cao"))
    title = P.unique("TK03 High")
    P.type_into(driver, L.TASK_TITLE, title)
    P.tap(driver, L.BTN_SAVE)
    _wait_loaded(driver)
    P.open_task(driver, title)
    assert P.visible(driver, L.text_contains("Cao"), timeout=8), "Không cập nhật chip ưu tiên 'Cao' sau khi chọn"

@pytest.mark.zephyr("TK-04")
def test_tk04_manager_form_has_assignee_section(driver):
    """[TK-04] Form của Quản lý có mục 'Gán cho', có chip 'Chưa gán' và danh sách thành viên hoạt động."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    assert P.logged_in(driver), "Đăng nhập Quản lý thất bại"
    P.tap(driver, L.BTN_ADD_TASK)
    P.wait(driver, L.TASK_TITLE)
    _scroll_down(driver)
    assert P.visible(driver, L.text_contains("Gán cho"), timeout=8), "Form của Quản lý thiếu mục 'Gán cho'"
    assert P.visible(driver, L.text_contains("Chưa gán"), timeout=5), "Thiếu chip mặc định 'Chưa gán'"

@pytest.mark.zephyr("TK-05")
def test_tk05_member_form_no_assignee_section(driver):
    """[TK-05] Form của Thành viên không có mục 'Gán cho', có dòng 'Việc bạn tạo sẽ được tự gán cho bạn.'."""
    P.login(driver, MEM_EMAIL, MEM_PASS)
    assert P.logged_in(driver), "Đăng nhập Thành viên A (tva@t.vn) thất bại"
    P.tap(driver, L.BTN_ADD_TASK)
    P.wait(driver, L.TASK_TITLE)
    _scroll_down(driver)
    assert not P.visible(driver, L.text_contains("Gán cho"), timeout=3), "Lỗi phân quyền UI: Form của Thành viên vẫn hiện mục 'Gán cho'!"
    assert P.visible(driver, L.text_contains("Việc bạn tạo sẽ được tự gán cho bạn"), timeout=5), "Thiếu dòng 'Việc bạn tạo sẽ được tự gán cho bạn.'"

@pytest.mark.zephyr("TK-06")
def test_tk06_edit_screen_prefills_old_data(driver):
    """[TK-06] Màn hình sửa hiển thị tiêu đề 'Sửa công việc' và điền sẵn dữ liệu cũ."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    assert P.logged_in(driver), "Đăng nhập Quản lý thất bại"
    title = P.unique("Viec mau 1")
    desc = "Mô tả cũ cần kiểm tra"
    P.create_task(driver, title, desc)
    P.open_task(driver, title)
    P.tap(driver, L.BTN_EDIT)

    assert P.visible(driver, L.text_any("Sửa công việc"), timeout=8), "Thiếu tiêu đề màn hình 'Sửa công việc'"
    assert driver.find_element(*L.TASK_TITLE).text == title, "Ô Tiêu đề không điền sẵn giá trị cũ"
    assert driver.find_element(*L.TASK_DESC).text == desc, "Ô Mô tả không điền sẵn giá trị cũ"

@pytest.mark.zephyr("TK-07")
def test_tk07_multiline_description_input(driver):
    """[TK-07] Ô Mô tả nhiều dòng: nhập 5 dòng bằng Enter -> hiển thị đủ 5 dòng không mất dòng."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    assert P.logged_in(driver), "Đăng nhập Quản lý thất bại"
    P.tap(driver, L.BTN_ADD_TASK)
    P.wait(driver, L.TASK_DESC)
    multiline = "Dòng 1\nDòng 2\nDòng 3\nDòng 4\nDòng 5"
    P.type_into(driver, L.TASK_DESC, multiline)
    val = driver.find_element(*L.TASK_DESC).text
    assert "Dòng 1" in val and "Dòng 5" in val, f"Ô Mô tả nhiều dòng bị mất dữ liệu (hiện tại: '{val}')"

@pytest.mark.zephyr("TK-08")
def test_tk08_title_and_due_date_placeholders(driver):
    """[TK-08] Gợi ý trong ô Tiêu đề ('VD: Lỗi không đăng nhập được') và Hạn ('2026-12-31')."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    assert P.logged_in(driver), "Đăng nhập Quản lý thất bại"
    P.tap(driver, L.BTN_ADD_TASK)
    P.wait(driver, L.TASK_TITLE)
    assert P.visible(driver, L.text_contains("VD: Lỗi không đăng nhập được"), timeout=5), "Thiếu placeholder 'VD: Lỗi không đăng nhập được'"
    assert P.visible(driver, L.text_contains("2026-12-31"), timeout=5), "Thiếu placeholder '2026-12-31' ở ô Hạn hoàn thành"

# =====================================================================
# PHẦN 2: CHỨC NĂNG TẠO & SỬA CÔNG VIỆC (TK-09 -> TK-20)
# =====================================================================

@pytest.mark.zephyr("TK-09")
def test_tk09_manager_create_title_only_task(driver):
    """[TK-09] Quản lý tạo việc chỉ có tiêu đề -> nằm trên cùng, Cần làm, Trung bình, Chưa gán, Không có hạn."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    assert P.logged_in(driver), "Đăng nhập Quản lý thất bại"
    title = P.unique("Việc kiểm thử 01")
    P.tap(driver, L.BTN_ADD_TASK)
    P.type_into(driver, L.TASK_TITLE, title)
    P.tap(driver, L.BTN_SAVE)
    _wait_loaded(driver)

    assert P.visible(driver, P.task_row(title), timeout=15), "Không thấy công việc vừa tạo trong danh sách"
    assert P.visible(driver, L.text_any("Cần làm"), timeout=5), "Thiếu trạng thái 'Cần làm'"
    assert P.visible(driver, L.text_contains("Chưa gán"), timeout=5), "Thiếu nhãn '👤 Chưa gán'"
    assert P.visible(driver, L.text_contains("Không có hạn"), timeout=5), "Thiếu nhãn '📅 Không có hạn'"

@pytest.mark.zephyr("TK-10")
def test_tk10_manager_create_full_assigned_task(driver):
    """[TK-10] Quản lý tạo việc đầy đủ (Cao, hạn 2027-01-15, gán Thành Viên A) -> chi tiết hiển thị đúng."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    assert P.logged_in(driver), "Đăng nhập Quản lý thất bại"
    title = P.unique("Việc đầy đủ")
    P.tap(driver, L.BTN_ADD_TASK)
    P.type_into(driver, L.TASK_TITLE, title)
    P.type_into(driver, L.TASK_DESC, "Mô tả thử")
    P.tap(driver, L.text_any("Cao"))
    P.type_into(driver, L.edit(3), "2027-01-15")
    _scroll_down(driver)
    if P.visible(driver, L.text_contains("Thành Viên A"), timeout=4):
        P.tap(driver, L.text_contains("Thành Viên A"))
    P.tap(driver, L.BTN_SAVE)
    _wait_loaded(driver)

    P.open_task(driver, title)
    assert P.visible(driver, L.text_contains("Cao"), timeout=8), "Chi tiết không hiện Ưu tiên Cao"
    assert P.visible(driver, L.text_contains("15/01/2027"), timeout=5), "Chi tiết không hiện Hạn '15/01/2027'"
    assert P.visible(driver, L.text_contains("Mô tả thử"), timeout=5), "Chi tiết không hiện mô tả 'Mô tả thử'"

@pytest.mark.zephyr("TK-11")
def test_tk11_empty_title_rejected(driver):
    """[TK-11] Không cho lưu khi tiêu đề trống -> hiện hộp thoại 'Thiếu thông tin' - 'Vui lòng nhập tiêu đề'."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    assert P.logged_in(driver), "Đăng nhập Quản lý thất bại"
    P.tap(driver, L.BTN_ADD_TASK)
    P.wait(driver, L.TASK_TITLE)
    P.tap(driver, L.BTN_SAVE)
    assert P.visible(driver, L.text_contains("Vui lòng nhập tiêu đề"), timeout=8), "Không hiện thông báo 'Vui lòng nhập tiêu đề'"
    if P.visible(driver, L.BTN_CONFIRM, timeout=3):
        P.tap(driver, L.BTN_CONFIRM)
    assert P.visible(driver, L.BTN_SAVE, timeout=5), "Không giữ nguyên màn hình form sau khi báo lỗi"

@pytest.mark.zephyr("TK-12")
def test_tk12_whitespace_only_title_rejected(driver):
    """[TK-12] Tiêu đề chỉ có 3 dấu cách bị từ chối như tiêu đề trống ('Vui lòng nhập tiêu đề')."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    assert P.logged_in(driver), "Đăng nhập Quản lý thất bại"
    P.tap(driver, L.BTN_ADD_TASK)
    P.type_into(driver, L.TASK_TITLE, "   ")
    P.tap(driver, L.BTN_SAVE)
    assert P.visible(driver, L.text_contains("Vui lòng nhập tiêu đề"), timeout=8), "Không từ chối tiêu đề chỉ gồm 3 dấu cách!"

@pytest.mark.zephyr("TK-13")
def test_tk13_invalid_due_date_format(driver):
    """[TK-13] Hạn sai định dạng ('31/12/2026') -> hộp thoại 'Sai định dạng' - 'Hạn phải có dạng YYYY-MM-DD...'."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    assert P.logged_in(driver), "Đăng nhập Quản lý thất bại"
    P.tap(driver, L.BTN_ADD_TASK)
    P.type_into(driver, L.TASK_TITLE, P.unique("BadDate"))
    P.type_into(driver, L.edit(3), "31/12/2026")
    P.tap(driver, L.BTN_SAVE)
    assert P.visible(driver, L.text_contains("YYYY-MM-DD"), timeout=8), "Không hiện thông báo 'Hạn phải có dạng YYYY-MM-DD...'"

@pytest.mark.zephyr("TK-14")
def test_tk14_nonexistent_calendar_date_rejected(driver):
    """[TK-14] Hạn là ngày không có trên lịch ('2026-02-30') -> từ chối với thông báo ngày hợp lệ."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    assert P.logged_in(driver), "Đăng nhập Quản lý thất bại"
    P.tap(driver, L.BTN_ADD_TASK)
    P.type_into(driver, L.TASK_TITLE, P.unique("Feb30"))
    P.type_into(driver, L.edit(3), "2026-02-30")
    P.tap(driver, L.BTN_SAVE)
    assert P.visible(driver, L.text_contains("Hạn phải là ngày hợp lệ"), timeout=8), \
        "Lỗi validation ngày: Không từ chối ngày không tồn tại '2026-02-30'!"

@pytest.mark.zephyr("TK-15")
def test_tk15_title_200_chars_boundary_accepted(driver):
    """[TK-15] Tiêu đề đúng 200 ký tự được chấp nhận (biên) -> tạo việc thành công."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    assert P.logged_in(driver), "Đăng nhập Quản lý thất bại"
    prefix = P.unique("T200")
    title_200 = prefix + ("a" * (200 - len(prefix)))
    P.create_task(driver, title_200, "Test biên 200 ký tự")
    _wait_loaded(driver)
    assert P.visible(driver, P.task_row(prefix), timeout=15), "Tiêu đề đúng 200 ký tự nhưng không tạo được công việc!"

@pytest.mark.zephyr("TK-16")
def test_tk16_title_201_chars_boundary_rejected(driver):
    """[TK-16] Tiêu đề 201 ký tự bị từ chối (biên) -> hiện 'Tiêu đề tối đa 200 ký tự'."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    assert P.logged_in(driver), "Đăng nhập Quản lý thất bại"
    P.tap(driver, L.BTN_ADD_TASK)
    P.type_into(driver, L.TASK_TITLE, "b" * 201)
    P.tap(driver, L.BTN_SAVE)
    assert P.visible(driver, L.text_contains("Tiêu đề tối đa 200 ký tự"), timeout=8), \
        "Không hiển thị thông báo 'Tiêu đề tối đa 200 ký tự' khi nhập 201 ký tự!"

@pytest.mark.zephyr("TK-17")
def test_tk17_member_task_auto_assigned_to_self(driver):
    """[TK-17] Thành viên tạo việc được tự gán cho mình -> 'Người thực hiện' và 'Người tạo' đều là Thành Viên A."""
    P.login(driver, MEM_EMAIL, MEM_PASS)
    assert P.logged_in(driver), "Đăng nhập Thành viên A thất bại"
    title = P.unique("Việc của A")
    P.create_task(driver, title, "Thành viên tự tạo việc")
    _wait_loaded(driver)
    P.open_task(driver, title)
    assert P.visible(driver, L.text_contains("Thành Viên A"), timeout=8), "Chi tiết công việc không tự gán 'Thành Viên A'"

@pytest.mark.zephyr("TK-18")
def test_tk18_cancel_button_discards_input(driver):
    """[TK-18] Bấm '← Huỷ' bỏ dữ liệu đang nhập -> về danh sách, không tạo việc 'Sẽ huỷ'."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    assert P.logged_in(driver), "Đăng nhập Quản lý thất bại"
    cancel_title = P.unique("Sẽ huỷ")
    P.tap(driver, L.BTN_ADD_TASK)
    P.type_into(driver, L.TASK_TITLE, cancel_title)
    P.tap(driver, L.text_contains("Huỷ"))
    _wait_loaded(driver)
    assert P.visible(driver, L.BTN_ADD_TASK, timeout=8), "Không quay về danh sách sau khi bấm '← Huỷ'"
    assert not P.visible(driver, P.task_row(cancel_title), timeout=3), f"Lỗi: Đã bấm '← Huỷ' nhưng công việc '{cancel_title}' vẫn được tạo!"

@pytest.mark.zephyr("TK-19")
def test_tk19_edit_title_records_history(driver):
    """[TK-19] Sửa tiêu đề và ghi vào lịch sử ('Sửa Tiêu đề: <cũ> → <mới>')."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    assert P.logged_in(driver), "Đăng nhập Quản lý thất bại"
    old_t = P.unique("Việc mẫu 1")
    new_t = f"{old_t} (đã sửa)"
    P.create_task(driver, old_t, "Test lịch sử sửa")
    P.open_task(driver, old_t)
    P.tap(driver, L.BTN_EDIT)
    P.type_into(driver, L.TASK_TITLE, new_t)
    P.tap(driver, L.BTN_SAVE)

    assert P.visible(driver, P.task_row(new_t), timeout=10), "Tiêu đề chi tiết chưa đổi sau khi sửa"
    _scroll_down(driver)
    assert P.visible(driver, L.text_contains("Sửa Tiêu đề:"), timeout=8), "Mục Lịch sử không ghi nhận dòng 'Sửa Tiêu đề:'"

@pytest.mark.zephyr("TK-20")
def test_tk20_save_without_changes_no_history(driver):
    """[TK-20] Lưu khi không thay đổi gì thì không sinh lịch sử ('Chưa có thay đổi nào')."""
    P.login(driver, MGR_EMAIL, MGR_PASS)
    assert P.logged_in(driver), "Đăng nhập Quản lý thất bại"
    title = P.unique("Việc mẫu 2")
    P.create_task(driver, title, "Test không sửa gì")
    P.open_task(driver, title)
    P.tap(driver, L.BTN_EDIT)
    P.tap(driver, L.BTN_SAVE)

    assert P.visible(driver, P.task_row(title), timeout=10), "Dữ liệu bị thay đổi ngoài ý muốn"
    _scroll_down(driver)
    assert P.visible(driver, L.text_contains("Chưa có thay đổi nào"), timeout=8), \
        "Lỗi lịch sử: Không sửa gì nhưng vẫn sinh bản ghi lịch sử thay vì 'Chưa có thay đổi nào'!"
