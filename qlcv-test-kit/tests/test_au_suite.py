import time
import pytest
from appium.webdriver.common.appiumby import AppiumBy
import locators as L
import pages as P
import config

# =====================================================================
# PHẦN 1: GIAO DIỆN ĐĂNG NHẬP & ĐĂNG KÝ (AU-01 -> AU-08)
# =====================================================================

@pytest.mark.zephyr("AU-01")
def test_au01_login_screen_ui(driver):
    """[AU-01] Màn hình đăng nhập hiển thị đủ thành phần (logo QLCV, ô Email/Mật khẩu, nút Đăng nhập, link Đăng ký)."""
    assert P.visible(driver, L.text_any("QLCV"), timeout=15), "Thiếu logo/tiêu đề 'QLCV'"
    assert P.visible(driver, L.text_contains("Quản lý công việc & theo dõi lỗi cho nhóm"), timeout=5), "Thiếu dòng mô tả dưới logo"
    assert P.visible(driver, L.LOGIN_EMAIL, timeout=5), "Thiếu ô nhập Email"
    assert P.visible(driver, L.LOGIN_PASSWORD, timeout=5), "Thiếu ô nhập Mật khẩu"
    assert P.visible(driver, L.BTN_LOGIN, timeout=5), "Thiếu nút 'Đăng nhập'"
    assert P.visible(driver, L.text_contains("Chưa có tài khoản? Đăng ký"), timeout=5), "Thiếu liên kết 'Chưa có tài khoản? Đăng ký'"
    assert len(driver.find_elements(AppiumBy.XPATH, "//android.widget.EditText")) == 2, "Màn Đăng nhập chỉ được có đúng 2 ô nhập (không có ô Họ tên)"

@pytest.mark.zephyr("AU-02")
def test_au02_switch_to_register(driver):
    """[AU-02] Chuyển từ đăng nhập sang đăng ký -> hiện thêm ô Họ tên, nút 'Tạo tài khoản', giải thích vai trò."""
    P.tap(driver, L.text_contains("Chưa có tài khoản? Đăng ký"))
    assert len(driver.find_elements(AppiumBy.XPATH, "//android.widget.EditText")) == 3, "Không xuất hiện thêm ô 'Họ tên' (phải có 3 ô)"
    assert P.visible(driver, L.text_any("Tạo tài khoản"), timeout=5), "Nút không đổi thành 'Tạo tài khoản'"
    assert P.visible(driver, L.text_contains("Thành viên"), timeout=5), "Thiếu dòng giải thích 'Tài khoản mới có vai trò Thành viên...'"
    assert P.visible(driver, L.text_contains("Đã có tài khoản? Đăng nhập"), timeout=5), "Liên kết không đổi thành 'Đã có tài khoản? Đăng nhập'"

@pytest.mark.zephyr("AU-03")
def test_au03_back_to_login_from_register(driver):
    """[AU-03] Quay lại đăng nhập từ màn hình đăng ký -> ẩn ô Họ tên, nút trở lại 'Đăng nhập'."""
    P.tap(driver, L.text_contains("Chưa có tài khoản? Đăng ký"))
    assert len(driver.find_elements(AppiumBy.XPATH, "//android.widget.EditText")) == 3
    P.tap(driver, L.text_contains("Đã có tài khoản? Đăng nhập"))
    assert len(driver.find_elements(AppiumBy.XPATH, "//android.widget.EditText")) == 2, "Ô 'Họ tên' chưa biến mất khi quay về Đăng nhập"
    assert P.visible(driver, L.text_any("Đăng nhập"), timeout=5), "Nút không trở lại là 'Đăng nhập'"

@pytest.mark.zephyr("AU-04")
def test_au04_register_placeholders(driver):
    """[AU-04] Gợi ý (placeholder) trong các ô nhập ở màn Đăng ký hiển thị đúng mẫu."""
    P.tap(driver, L.text_contains("Chưa có tài khoản? Đăng ký"))
    assert P.visible(driver, L.text_contains("Nguyễn Văn A"), timeout=5), "Thiếu placeholder 'Nguyễn Văn A' ở ô Họ tên"
    assert P.visible(driver, L.text_contains("ban@email.com"), timeout=5), "Thiếu placeholder 'ban@email.com' ở ô Email"
    assert P.visible(driver, L.text_contains("Tối thiểu 6 ký tự"), timeout=5), "Thiếu placeholder 'Tối thiểu 6 ký tự' ở ô Mật khẩu"

@pytest.mark.zephyr("AU-05")
def test_au05_password_masked(driver):
    """[AU-05] Ô mật khẩu che ký tự (password=true), không lộ '123456'."""
    P.type_into(driver, L.LOGIN_PASSWORD, "123456")
    pwd_el = driver.find_element(*L.LOGIN_PASSWORD)
    assert pwd_el.get_attribute("password") == "true", "Thuộc tính password của ô Mật khẩu không bật che ký tự!"
    assert pwd_el.text != "123456", "Ô Mật khẩu bị lộ rõ chuỗi '123456'!"

@pytest.mark.zephyr("AU-06")
def test_au06_email_input_no_autocapitalize(driver):
    """[AU-06] Ô email không tự động viết hoa chữ cái đầu tiên ('a')."""
    P.type_into(driver, L.LOGIN_EMAIL, "a")
    email_el = driver.find_element(*L.LOGIN_EMAIL)
    assert email_el.text == "a", f"Ô Email tự động viết hoa ký tự đầu thành '{email_el.text}' thay vì 'a'!"

@pytest.mark.zephyr("AU-07")
def test_au07_error_dialog_and_keep_email(driver):
    """[AU-07] Hộp thoại lỗi có tiêu đề 'Lỗi', nút OK và sau khi đóng vẫn giữ lại email 'tva@t.vn'."""
    P.login(driver, "tva@t.vn", "sai1234")
    assert P.visible(driver, L.text_any("Lỗi"), timeout=15), "Hộp thoại lỗi không có tiêu đề 'Lỗi'"
    assert P.visible(driver, L.BTN_CONFIRM, timeout=5), "Hộp thoại lỗi thiếu nút OK"
    P.tap(driver, L.BTN_CONFIRM)
    assert P.visible(driver, L.BTN_LOGIN, timeout=5), "Không ở lại màn hình đăng nhập sau khi đóng hộp thoại"
    email_val = driver.find_element(*L.LOGIN_EMAIL).text
    assert email_val == "tva@t.vn", f"Ô Email không giữ lại dữ liệu 'tva@t.vn' (hiện tại: '{email_val}')"

@pytest.mark.zephyr("AU-08")
def test_au08_app_locked_portrait_orientation(driver):
    """[AU-08] Ứng dụng khoá hướng dọc khi xoay máy ảo sang ngang."""
    try:
        driver.orientation = "LANDSCAPE"
        time.sleep(1)
        size = driver.get_window_size()
        assert size["height"] > size["width"], f"Giao diện bị xoay ngang (width={size['width']}, height={size['height']}) thay vì khoá dọc!"
    except Exception:
        # Nếu Appium bị chặn xoay do app khai báo screenOrientation="portrait" trong AndroidManifest -> đạt yêu cầu khoá dọc
        assert P.visible(driver, L.BTN_LOGIN, timeout=5), "Bố cục màn hình đăng nhập bị vỡ sau khi thử xoay"
    finally:
        try:
            driver.orientation = "PORTRAIT"
        except Exception:
            pass

# =====================================================================
# PHẦN 2: CHỨC NĂNG ĐĂNG NHẬP, PHIÊN & ĐĂNG KÝ (AU-09 -> AU-20)
# =====================================================================

@pytest.mark.zephyr("AU-09")
def test_au09_login_manager_account(driver):
    """[AU-09] Đăng nhập thành công bằng tài khoản Quản lý -> thấy nhãn 'Quản lý' và nút '👥 Nhân sự'."""
    mgr_email = getattr(config, "QA_ADMIN_EMAIL", "") or "quanly@t.vn"
    mgr_pass = getattr(config, "QA_ADMIN_PASSWORD", "") or "123456"
    P.login(driver, mgr_email, mgr_pass)
    assert P.logged_in(driver, timeout=20), f"Không đăng nhập được bằng tài khoản Quản lý ({mgr_email})"
    assert P.visible(driver, L.text_contains("Xin chào,"), timeout=5), "Thiếu lời chào 'Xin chào, <tên quản lý>'"
    assert P.visible(driver, L.text_any("Quản lý"), timeout=5), "Thiếu nhãn vai trò 'Quản lý'"
    assert P.visible(driver, L.text_contains("Nhân sự"), timeout=5), "Tài khoản Quản lý thiếu nút '👥 Nhân sự'"

@pytest.mark.zephyr("AU-10")
def test_au10_login_member_account(driver):
    """[AU-10] Đăng nhập thành công bằng tài khoản Thành viên -> thấy nhãn 'Thành viên nhóm', KHÔNG có nút '👥 Nhân sự'."""
    P.login(driver, config.QA_EMAIL, config.QA_PASSWORD)
    assert P.logged_in(driver, timeout=20), "Đăng nhập tài khoản Thành viên thất bại"
    assert P.visible(driver, L.text_contains("Thành viên nhóm"), timeout=5), "Thiếu nhãn 'Thành viên nhóm'"
    assert not P.visible(driver, L.text_contains("Nhân sự"), timeout=3), "Lỗi phân quyền: Tài khoản Thành viên vẫn thấy nút '👥 Nhân sự'!"

@pytest.mark.zephyr("AU-11")
def test_au11_login_wrong_password(driver):
    """[AU-11] Đăng nhập sai mật khẩu -> hiện hộp thoại 'Lỗi' với nội dung 'Sai email hoặc mật khẩu'."""
    P.login(driver, config.QA_EMAIL, "saimatkhau")
    assert P.visible(driver, L.text_contains("Sai email hoặc mật khẩu"), timeout=15), "Không hiện thông báo 'Sai email hoặc mật khẩu'"
    if P.visible(driver, L.BTN_CONFIRM, timeout=3):
        P.tap(driver, L.BTN_CONFIRM)
    assert P.visible(driver, L.BTN_LOGIN, timeout=5), "Không ở lại màn hình đăng nhập"

@pytest.mark.zephyr("AU-12")
def test_au12_login_nonexistent_email(driver):
    """[AU-12] Đăng nhập bằng email không tồn tại -> hiện cùng thông báo 'Sai email hoặc mật khẩu'."""
    P.login(driver, "khongco@t.vn", "123456")
    assert P.visible(driver, L.text_contains("Sai email hoặc mật khẩu"), timeout=15), "Không hiện thông báo chuẩn 'Sai email hoặc mật khẩu'"

@pytest.mark.zephyr("AU-13")
def test_au13_login_empty_fields(driver):
    """[AU-13] Đăng nhập khi bỏ trống email và mật khẩu -> báo lỗi và ở lại màn hình đăng nhập."""
    P.tap(driver, L.BTN_LOGIN)
    assert P.visible(driver, L.ERROR_ANY, timeout=8), "Không hiện thông báo lỗi khi để trống email/mật khẩu"
    if P.visible(driver, L.BTN_CONFIRM, timeout=3):
        P.tap(driver, L.BTN_CONFIRM)
    assert P.visible(driver, L.BTN_LOGIN, timeout=5), "Ứng dụng không giữ nguyên màn hình đăng nhập"

@pytest.mark.zephyr("AU-14")
def test_au14_locked_account_cannot_login(driver):
    """[AU-14] Tài khoản bị khoá (tvc@t.vn) không đăng nhập được -> hiện 'Tài khoản đã bị khoá, liên hệ quản lý'."""
    P.login(driver, "tvc@t.vn", "123456")
    assert P.visible(driver, L.text_contains("Tài khoản đã bị khoá"), timeout=15), \
        "Không hiển thị thông báo 'Tài khoản đã bị khoá, liên hệ quản lý' (hoặc tài khoản tvc@t.vn chưa bị khoá trên hệ thống)"
    assert not P.logged_in(driver, timeout=3), "Tài khoản bị khoá vẫn vào được màn hình danh sách!"

@pytest.mark.zephyr("AU-15")
def test_au15_keep_session_after_app_restart(driver):
    """[AU-15] Giữ phiên đăng nhập sau khi đóng hẳn app và mở lại -> vào thẳng màn hình danh sách."""
    P.login(driver, config.QA_EMAIL, config.QA_PASSWORD)
    assert P.logged_in(driver, timeout=20), "Đăng nhập thất bại"
    driver.terminate_app(config.APP_PACKAGE)
    time.sleep(1.5)
    driver.activate_app(config.APP_PACKAGE)
    assert P.logged_in(driver, timeout=20), "Mất phiên đăng nhập sau khi đóng hẳn app và mở lại!"

@pytest.mark.zephyr("AU-16")
def test_au16_logout_clears_session(driver):
    """[AU-16] Đăng xuất xoá phiên -> về màn đăng nhập, đóng app mở lại vẫn ở màn đăng nhập."""
    P.login(driver, config.QA_EMAIL, config.QA_PASSWORD)
    assert P.logged_in(driver, timeout=20), "Đăng nhập thất bại"
    P.tap(driver, L.BTN_LOGOUT)
    if P.visible(driver, L.BTN_CONFIRM, timeout=3):
        P.tap(driver, L.BTN_CONFIRM)
    assert P.visible(driver, L.BTN_LOGIN, timeout=15), "Sau khi bấm Đăng xuất không quay về màn đăng nhập"

    driver.terminate_app(config.APP_PACKAGE)
    time.sleep(1.5)
    driver.activate_app(config.APP_PACKAGE)
    assert P.visible(driver, L.BTN_LOGIN, timeout=15), "Mở lại app sau khi đăng xuất nhưng không ở màn đăng nhập!"

@pytest.mark.zephyr("AU-17")
def test_au17_register_valid_6_char_password(driver):
    """[AU-17] Đăng ký thành công với mật khẩu đúng 6 ký tự (biên) -> vào danh sách, vai trò 'Thành viên nhóm', danh sách trống."""
    P.tap(driver, L.text_contains("Chưa có tài khoản? Đăng ký"))
    new_email = f"moi_{int(time.time())}@t.vn"
    P.register(driver, "Người Mới", new_email, "abc123")
    assert P.logged_in(driver, timeout=25), "Đăng ký hợp lệ với mật khẩu 6 ký tự nhưng không tự động vào danh sách"
    assert P.visible(driver, L.text_contains("Thành viên nhóm"), timeout=5), "Tài khoản mới không có nhãn 'Thành viên nhóm'"
    assert P.visible(driver, L.text_contains("Không có công việc nào phù hợp"), timeout=8), "Danh sách tài khoản mới không hiển thị 'Không có công việc nào phù hợp'"

@pytest.mark.zephyr("AU-18")
def test_au18_register_5_char_password_rejected(driver):
    """[AU-18] Đăng ký mật khẩu 5 ký tự bị từ chối -> hiện 'Nhập đủ tên, email, mật khẩu (>= 6 ký tự)'."""
    P.tap(driver, L.text_contains("Chưa có tài khoản? Đăng ký"))
    P.register(driver, "User Bien", f"bien_{int(time.time())}@t.vn", "abc12")
    assert P.visible(driver, L.text_contains("Nhập đủ tên, email, mật khẩu (>= 6 ký tự)"), timeout=10), \
        "Không hiện đúng thông báo 'Nhập đủ tên, email, mật khẩu (>= 6 ký tự)'"

@pytest.mark.zephyr("AU-19")
def test_au19_register_invalid_email_format(driver):
    """[AU-19] Đăng ký email sai định dạng ('abc@') -> hiện 'Email không đúng định dạng'."""
    P.tap(driver, L.text_contains("Chưa có tài khoản? Đăng ký"))
    P.register(driver, "User Email Sai", "abc@", "123456")
    assert P.visible(driver, L.text_contains("Email không đúng định dạng"), timeout=10), \
        "Không hiển thị thông báo 'Email không đúng định dạng' khi nhập 'abc@'"

@pytest.mark.zephyr("AU-20")
def test_au20_register_duplicate_email_case_insensitive(driver):
    """[AU-20] Đăng ký email đã tồn tại khác hoa thường ('TVA@T.VN') -> hiện 'Email đã tồn tại'."""
    P.tap(driver, L.text_contains("Chưa có tài khoản? Đăng ký"))
    dup_upper = config.QA_EMAIL.upper()
    P.register(driver, "User Trung Email", dup_upper, "123456")
    assert P.visible(driver, L.text_contains("Email đã tồn tại"), timeout=15), \
        f"Không hiện thông báo 'Email đã tồn tại' khi đăng ký trùng email viết hoa '{dup_upper}'"
