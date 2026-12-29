import asyncio
from colorama import Fore, Style, init
from playwright.async_api import async_playwright
from config import config

init(autoreset=True)


def log(color, msg):
    print(f"{color}{msg}{Style.RESET_ALL}")


async def is_blocked(page) -> bool:
    """True if the site is showing its 'access temporarily limited' / CAPTCHA page."""
    try:
        text = (await page.inner_text("body", timeout=5000)).lower()
    except Exception:
        return False
    return any(m in text for m in config.BLOCK_MARKERS)


async def wait_for_human(page, reason: str) -> bool:
    """Pause so a person can solve the CAPTCHA in the visible browser window."""
    if config.HEADLESS:
        log(Fore.RED, f"[!] {reason} Cannot continue in headless mode - set HEADLESS=False.")
        return False
    log(Fore.YELLOW, f"[!] {reason}")
    log(Fore.YELLOW, f"[!] Solve it in the browser window. Waiting up to {config.MANUAL_WAIT_SECONDS}s...")
    waited = 0
    while waited < config.MANUAL_WAIT_SECONDS:
        await asyncio.sleep(3)
        waited += 3
        if not await is_blocked(page):
            log(Fore.GREEN, "[+] Block page cleared, continuing.")
            return True
    log(Fore.RED, "[-] Timed out waiting for the CAPTCHA to be solved.")
    return False


class LoginManager:
    def __init__(self):
        self._pw = None
        self.context = None
        self.page = None

    async def initialize_browser(self):
        log(Fore.YELLOW, "[*] Starting browser (persistent profile)...")
        self._pw = await async_playwright().start()
        self.context = await self._pw.chromium.launch_persistent_context(
            config.PROFILE_DIR,
            headless=config.HEADLESS,
            viewport={"width": 1366, "height": 850},
            locale="it-IT",
        )
        self.context.set_default_timeout(config.BROWSER_TIMEOUT)
        self.context.set_default_navigation_timeout(config.NAVIGATION_TIMEOUT)
        self.page = self.context.pages[0] if self.context.pages else await self.context.new_page()
        log(Fore.GREEN, "[+] Browser ready")

    def _logged_in(self) -> bool:
        u = self.page.url
        return "prenotami.esteri.it" in u and "iam.esteri.it" not in u

    async def login(self) -> bool:
        try:
            log(Fore.YELLOW, "[*] Opening site...")
            await self.page.goto(config.LOGIN_URL, wait_until="domcontentloaded")
            await asyncio.sleep(3)

            if await is_blocked(self.page):
                if not await wait_for_human(self.page, "Site shows the anti-automation CAPTCHA page."):
                    return False
                await asyncio.sleep(2)

            # Session from a previous run may still be valid
            if self._logged_in():
                log(Fore.GREEN, "[+] Already logged in (saved session)")
                return True

            log(Fore.YELLOW, "[*] Filling login form...")
            await self.page.wait_for_selector(config.USERNAME_INPUT, state="visible")
            await self.page.fill(config.USERNAME_INPUT, config.USERNAME)
            await self.page.fill(config.PASSWORD_INPUT, config.PASSWORD)
            await self.page.click(config.LOGIN_BUTTON)

            # Wait until we leave the IAM domain (or a CAPTCHA appears)
            for _ in range(40):
                await asyncio.sleep(1.5)
                if await is_blocked(self.page):
                    if not await wait_for_human(self.page, "CAPTCHA appeared after login."):
                        return False
                if self._logged_in():
                    log(Fore.GREEN, f"[+] Login successful: {self.page.url}")
                    return True

            log(Fore.RED, f"[-] Login did not complete. URL: {self.page.url}")
            return False
        except Exception as e:
            log(Fore.RED, f"[-] Login error: {e}")
            return False

    async def take_screenshot(self, filename="screenshot.png"):
        try:
            await self.page.screenshot(path=filename)
            log(Fore.CYAN, f"[~] Screenshot saved: {filename}")
        except Exception as e:
            log(Fore.RED, f"[-] Screenshot failed: {e}")

    async def close(self):
        try:
            if self.context:
                await self.context.close()
            if self._pw:
                await self._pw.stop()
        except Exception:
            pass
        log(Fore.YELLOW, "[*] Browser closed")
