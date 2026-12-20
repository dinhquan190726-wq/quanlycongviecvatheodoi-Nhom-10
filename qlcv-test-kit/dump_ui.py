"""Chụp ảnh + dump cây UI của màn hình đang mở để lấy locator chính xác.
Dùng:  python dump_ui.py login
       python dump_ui.py register
       python dump_ui.py task_detail
       python dump_ui.py empty_save
"""
import sys
import time
from pathlib import Path
from appium.webdriver.common.appiumby import AppiumBy
from conftest_driver import make_driver
import locators as L
import pages as P
import config

name = sys.argv[1] if len(sys.argv) > 1 else "screen"
Path("ui_dump").mkdir(exist_ok=True)
d = make_driver()


def ensure_logged_in():
    if not P.visible(d, L.HOME_MARKER, timeout=3):
        P.login(d, config.QA_EMAIL, config.QA_PASSWORD)


if name == "register":
    P.tap(d, L.LINK_TO_REGISTER, timeout=15)
    time.sleep(1.5)

elif name == "task_detail":
    ensure_logged_in()
    title = f"Dump task {P.unique('d')}"
    P.create_task(d, title)
    P.tap(d, P.task_row(title))
    P.visible(d, (AppiumBy.XPATH, "//*[@text='← Quay lại']"), timeout=15)
    time.sleep(0.5)

elif name == "empty_save":
    ensure_logged_in()
    P.tap(d, L.BTN_ADD_TASK)
    P.tap(d, L.BTN_SAVE)
    time.sleep(1.5)

d.save_screenshot(f"ui_dump/{name}.png")
Path(f"ui_dump/{name}.xml").write_text(d.page_source, encoding="utf-8")
print("Đã lưu ui_dump/%s.xml và .png - tìm các thuộc tính text=, hint=, content-desc=" % name)
d.quit()