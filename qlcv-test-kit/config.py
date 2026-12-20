import os
from dotenv import load_dotenv

load_dotenv(override=True)  # .env luôn thắng biến môi trường cũ của Windows/PowerShell


def env(name, default=""):
    return os.getenv(name, default).split("#")[0].strip()


APPIUM_URL = env("APPIUM_URL", "http://127.0.0.1:4723")
APK_PATH = env("APK_PATH")
ANDROID_UDID = env("ANDROID_UDID")
APP_PACKAGE = env("APP_PACKAGE", "com.nhom.qlcv")
API_BASE_URL = env("API_BASE_URL")
QA_EMAIL = env("QA_EMAIL")
QA_PASSWORD = env("QA_PASSWORD")
QA_ADMIN_EMAIL = env("QA_ADMIN_EMAIL")
QA_ADMIN_PASSWORD = env("QA_ADMIN_PASSWORD")

ZEPHYR_TOKEN = env("ZEPHYR_TOKEN")
ZEPHYR_BASE_URL = env("ZEPHYR_BASE_URL", "https://api.zephyrscale.smartbear.com/v2")
JIRA_PROJECT_KEY = env("JIRA_PROJECT_KEY")
ZEPHYR_FOLDER_ID = env("ZEPHYR_FOLDER_ID")

JIRA_BASE_URL = env("JIRA_BASE_URL").rstrip("/")
JIRA_EMAIL = env("JIRA_EMAIL")
JIRA_API_TOKEN = env("JIRA_API_TOKEN")
JIRA_ISSUE_TYPE = env("JIRA_ISSUE_TYPE", "Task")
