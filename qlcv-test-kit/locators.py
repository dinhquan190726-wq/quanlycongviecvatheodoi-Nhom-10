"""TẬP TRUNG mọi locator ở đây. Nhãn chữ bên dưới là DỰ ĐOÁN từ chức năng app.
Chạy `python dump_ui.py` trên màn hình thật để lấy đúng text/hint rồi sửa tại đây."""
from appium.webdriver.common.appiumby import AppiumBy


def text_any(*labels):
    cond = " or ".join(f"@text='{l}'" for l in labels)
    return (AppiumBy.XPATH, f"//*[{cond}]")


def text_contains(label):
    return (AppiumBy.XPATH, f"//*[contains(@text,'{label}')]")


def edit(index):
    """Ô nhập thứ index (bắt đầu từ 1) trên màn hình hiện tại - ít phụ thuộc nhãn."""
    return (AppiumBy.XPATH, f"(//android.widget.EditText)[{index}]")


# ---- Đăng nhập ----
LOGIN_EMAIL, LOGIN_PASSWORD = edit(1), edit(2)
BTN_LOGIN = text_any("Đăng nhập", "ĐĂNG NHẬP", "Login")
LINK_TO_REGISTER = text_any("Đăng ký", "Đăng ký ngay", "Chưa có tài khoản? Đăng ký", "Register")

# ---- Đăng ký ----
REG_NAME, REG_EMAIL, REG_PASSWORD = edit(1), edit(2), edit(3)
BTN_REGISTER = text_any("Tạo tài khoản", "Đăng ký", "ĐĂNG KÝ", "Register")

# ---- Màn chính / công việc ----
HOME_MARKER = text_any("Đăng xuất", "Cần làm")
BTN_ADD_TASK = text_any("＋", "+", "Thêm công việc", "Thêm", "Tạo công việc")
TASK_TITLE, TASK_DESC = edit(1), edit(2)
BTN_SAVE = text_any("Lưu", "LƯU", "Tạo", "Save")
BTN_EDIT = text_any("Sửa", "Chỉnh sửa", "Edit")
BTN_DELETE = text_any("Xóa", "Xoá", "Delete")
BTN_CONFIRM = (AppiumBy.ID, "android:id/button1")  # nút OK của Alert gốc Android
STATUS_NEXT = (AppiumBy.XPATH,
    "//*[contains(@text,'Đang làm') or contains(@text,'Đang thực hiện') or contains(@text,'In Progress')]")

# ---- Điều hướng / đăng xuất ----
BTN_MENU = text_any("Tài khoản", "Cá nhân", "Menu", "Hồ sơ")
BTN_LOGOUT = text_any("Đăng xuất", "ĐĂNG XUẤT", "Logout")

# ---- Thông báo lỗi chung (toast/alert/text) ----
ERROR_ANY = (AppiumBy.XPATH,
             "//*[contains(@text,'lỗi') or contains(@text,'Lỗi') or contains(@text,'không') "
             "or contains(@text,'Không') or contains(@text,'bắt buộc') or contains(@text,'sai') "
             "or contains(@text,'tồn tại') or contains(@text,'rror') or contains(@text,'nvalid') "
             "or contains(@text,'Thiếu') or contains(@text,'thiếu') or contains(@text,'Vui lòng')]")