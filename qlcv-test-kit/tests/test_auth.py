import pytest
import config
import locators as L
import pages as P


@pytest.mark.zephyr("AUTH-01")
def test_register_success(driver, shot):
    P.go_to_register(driver)
    shot("form-dang-ky")
    email = f"{P.unique()}@example.com"
    P.register(driver, "QA Auto", email, config.QA_PASSWORD)
    shot("sau-khi-dang-ky")
    # Thành công = vào thẳng app hoặc quay về màn Đăng nhập (tùy thiết kế): sửa lại theo đặc tả
    assert P.logged_in(driver) or P.visible(driver, L.BTN_LOGIN)


@pytest.mark.zephyr("AUTH-02")
def test_register_duplicate_email(driver, shot):
    P.go_to_register(driver)
    P.register(driver, "QA Auto", config.QA_EMAIL, config.QA_PASSWORD)
    shot("email-trung")
    assert P.visible(driver, L.ERROR_ANY), "Không thấy thông báo email đã tồn tại"
    assert not P.logged_in(driver, timeout=3)


@pytest.mark.zephyr("AUTH-03")
def test_register_empty_fields(driver, shot):
    P.go_to_register(driver)
    P.tap(driver, L.BTN_REGISTER)
    shot("de-trong")
    assert P.visible(driver, L.ERROR_ANY) or P.visible(driver, L.BTN_REGISTER)
    assert not P.logged_in(driver, timeout=3)


@pytest.mark.zephyr("AUTH-04")
def test_login_success(driver, shot):
    P.login(driver, config.QA_EMAIL, config.QA_PASSWORD)
    shot("sau-khi-bam-dang-nhap")
    assert P.logged_in(driver), "Không vào được màn hình chính"


@pytest.mark.zephyr("AUTH-05")
def test_login_wrong_password(driver, shot):
    P.login(driver, config.QA_EMAIL, "Wrong@123")
    shot("sai-mat-khau")
    assert P.visible(driver, L.ERROR_ANY), "Không thấy thông báo lỗi đăng nhập"
    assert not P.logged_in(driver, timeout=3)


@pytest.mark.zephyr("AUTH-06")
def test_login_empty(driver, shot):
    P.tap(driver, L.BTN_LOGIN)
    shot("de-trong")
    assert P.visible(driver, L.ERROR_ANY) or P.visible(driver, L.BTN_LOGIN)
    assert not P.logged_in(driver, timeout=3)


@pytest.mark.zephyr("AUTH-07")
def test_logout(driver, shot):
    P.login(driver, config.QA_EMAIL, config.QA_PASSWORD)
    assert P.logged_in(driver)
    if P.visible(driver, L.BTN_MENU, 5):
        P.tap(driver, L.BTN_MENU)
    P.tap(driver, L.BTN_LOGOUT)
    shot("sau-dang-xuat")
    assert P.visible(driver, L.BTN_LOGIN), "Không quay về màn Đăng nhập"


@pytest.mark.zephyr("AUTH-08")
def test_session_persists(driver, shot):
    P.login(driver, config.QA_EMAIL, config.QA_PASSWORD)
    assert P.logged_in(driver)
    driver.terminate_app(config.APP_PACKAGE)
    driver.activate_app(config.APP_PACKAGE)
    shot("sau-khi-mo-lai")
    assert P.logged_in(driver, timeout=30), "Phiên đăng nhập không được giữ"
