import os
from pathlib import Path
from dotenv import dotenv_values, load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = BASE_DIR / ".env"
load_dotenv(ENV_FILE)
_file = dotenv_values(ENV_FILE)


def _get(*names, default=None):
    """Read a setting from the real .env file first, then the OS environment.
    (Windows already defines USERNAME as your Windows account name, so plain
    os.getenv("USERNAME") would return the wrong value.)"""
    for n in names:
        if _file.get(n):
            return _file[n]
    for n in names:
        if n != "USERNAME" and os.getenv(n):
            return os.getenv(n)
    return default


class Config:
    USERNAME = _get("PRENOTAMI_USER", "USERNAME")
    PASSWORD = _get("PRENOTAMI_PASS", "PASSWORD")
    LOGIN_URL = _get("LOGIN_URL", default="https://prenotami.esteri.it/Services")
    SERVICES_URL = _get("SERVICES_URL", default="https://prenotami.esteri.it/Services")
    SERVICE_ID = _get("SERVICE_ID", default="2359")
    # Polling too fast is what gets the account/IP flagged as automated.
    CHECK_INTERVAL = max(60, int(_get("CHECK_INTERVAL", default="120")))
    HEADLESS = str(_get("HEADLESS", default="False")).lower() == "true"
    # How long to wait for YOU to solve a CAPTCHA in the open browser window.
    MANUAL_WAIT_SECONDS = int(_get("MANUAL_WAIT_SECONDS", default="600"))

    BROWSER_TIMEOUT = 30000
    NAVIGATION_TIMEOUT = 45000

    # Browser profile is kept on disk so the session (and a solved CAPTCHA)
    # survives restarts and the bot doesn't need to log in every run.
    PROFILE_DIR = str(BASE_DIR / "browser_profile")

    # Selectors (ForgeRock login form)
    USERNAME_INPUT = "input[name='callback_1']"
    PASSWORD_INPUT = "input[name='callback_2']"
    LOGIN_BUTTON = "button[type='submit'], input[type='submit']"

    # Text that appears on the block / CAPTCHA page
    BLOCK_MARKERS = (
        "accesso temporaneamente limitato",
        "potenzialmente automatizzato",
        "incident id",
    )

    @property
    def booking_link(self):
        return f"a[href='/Services/Booking/{self.SERVICE_ID}']"

    def validate(self):
        missing = [n for n, v in (("PRENOTAMI_USER", self.USERNAME),
                                  ("PRENOTAMI_PASS", self.PASSWORD)) if not v]
        if missing:
            raise SystemExit(f"Missing in .env: {', '.join(missing)}")


config = Config()
