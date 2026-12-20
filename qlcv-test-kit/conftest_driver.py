from appium import webdriver
from appium.options.android import UiAutomator2Options
import config


def make_driver(install_apk=True):
    opts = UiAutomator2Options()
    opts.platform_name = "Android"
    opts.automation_name = "UiAutomator2"
    if install_apk and config.APK_PATH:
        opts.app = config.APK_PATH
    opts.app_package = config.APP_PACKAGE
    opts.app_activity = f"{config.APP_PACKAGE}.MainActivity"
    opts.no_reset = True
    opts.auto_grant_permissions = True
    opts.new_command_timeout = 300
    if config.ANDROID_UDID:
        opts.udid = config.ANDROID_UDID
    return webdriver.Remote(config.APPIUM_URL, options=opts)
