import time
from pathlib import Path
from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, StaleElementReferenceException
import locators as L

DEFAULT_TIMEOUT = 90   # server Render free tier có thể mất ~60s để "thức dậy"
SHORT = 8

# Dấu hiệu đang ở màn chi tiết công việc
BACK = (AppiumBy.XPATH, "//*[@text='← Quay lại']")


def wait(driver, loc, timeout=DEFAULT_TIMEOUT):
    return WebDriverWait(driver, timeout).until(EC.visibility_of_element_located(loc))


def visible(driver, loc, timeout=SHORT):
    try:
        wait(driver, loc, timeout)
        return True
    except TimeoutException:
        return False


def tap(driver, loc, timeout=DEFAULT_TIMEOUT):
    wait(driver, loc, timeout).click()


def type_into(driver, loc, text, timeout=DEFAULT_TIMEOUT):
    for attempt in range(4):
        try:
            el = wait(driver, loc, timeout)
            el.click()
            el.clear()
            el.send_keys(text)
            break
        except StaleElementReferenceException:
            if attempt == 3:
                raise
            time.sleep(1)   # màn hình vừa render lại -> tìm lại phần tử rồi nhập lại
    try:
        driver.hide_keyboard()
    except Exception:
        pass


def unique(prefix="qa"):
    return f"{prefix}_{int(time.time())}"


def go_to_register(driver):
    tap(driver, L.LINK_TO_REGISTER)


def login(driver, email, password):
    type_into(driver, L.LOGIN_EMAIL, email)
    type_into(driver, L.LOGIN_PASSWORD, password)
    tap(driver, L.BTN_LOGIN)


def register(driver, name, email, password):
    type_into(driver, L.REG_NAME, name)
    type_into(driver, L.REG_EMAIL, email)
    type_into(driver, L.REG_PASSWORD, password)
    tap(driver, L.BTN_REGISTER)


def logged_in(driver, timeout=DEFAULT_TIMEOUT):
    return visible(driver, L.HOME_MARKER, timeout)


def create_task(driver, title, desc="Tạo bởi auto test"):
    tap(driver, L.BTN_ADD_TASK)
    wait(driver, L.TASK_DESC)   # màn danh sách chỉ có 1 ô nhập (ô tìm kiếm); form có >= 2 ô
    type_into(driver, L.TASK_TITLE, title)
    type_into(driver, L.TASK_DESC, desc)
    tap(driver, L.BTN_SAVE)


def task_row(title):
    return L.text_contains(title)


def task_card(title):
    """Thẻ (ViewGroup clickable) bao quanh dòng công việc - bấm vào thẻ chắc hơn bấm vào chữ."""
    return (AppiumBy.XPATH,
            f"//*[contains(@text,'{title}')]/ancestor::android.view.ViewGroup[@clickable='true'][1]")


def open_task(driver, title):
    """Đợi danh sách tải xong (hết spinner), bấm vào công việc, xác nhận đã vào màn chi tiết."""
    WebDriverWait(driver, 60).until(
        EC.invisibility_of_element_located((AppiumBy.CLASS_NAME, "android.widget.ProgressBar")))
    for _ in range(3):
        tap(driver, task_card(title), timeout=15)
        if visible(driver, BACK, 6):
            return
    Path("ui_dump").mkdir(exist_ok=True)
    Path("ui_dump/open_task_fail.xml").write_text(driver.page_source, encoding="utf-8")
    raise AssertionError("Bấm vào công việc nhưng không mở được màn chi tiết")
