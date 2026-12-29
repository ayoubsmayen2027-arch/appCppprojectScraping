import asyncio
from datetime import datetime
from colorama import Fore, Style
from config import config
from login import is_blocked, wait_for_human

AVAILABLE_WORDS = ("réserve", "reserve", "prenota", "book")


def log(color, msg):
    print(f"{color}{msg}{Style.RESET_ALL}")


class SessionLost(Exception):
    """Redirected back to the login page."""


class ReservationScraper:
    def __init__(self, page):
        self.page = page

    async def load_services(self):
        await self.page.goto(config.SERVICES_URL, wait_until="domcontentloaded")
        await asyncio.sleep(2)
        if await is_blocked(self.page):
            if not await wait_for_human(self.page, "Anti-automation CAPTCHA shown."):
                raise RuntimeError("blocked")
            await self.page.goto(config.SERVICES_URL, wait_until="domcontentloaded")
            await asyncio.sleep(2)
        if "iam.esteri.it" in self.page.url:
            raise SessionLost()

    async def navigate_to_services(self) -> bool:
        try:
            log(Fore.YELLOW, "[*] Loading services page...")
            await self.load_services()
            log(Fore.GREEN, "[+] Services page loaded")
            return True
        except SessionLost:
            log(Fore.RED, "[-] Redirected to login")
            return False
        except Exception as e:
            log(Fore.RED, f"[-] Navigation error: {e}")
            return False

    async def check_reservation_available(self) -> dict:
        now = datetime.now()
        log(Fore.CYAN, f"[~] Checking at {now:%Y-%m-%d %H:%M:%S}")
        try:
            await self.load_services()
            btn = await self.page.query_selector(f"{config.booking_link} button")
            if not btn:
                log(Fore.RED, "[-] Reserve button not found (service row missing)")
                return {"available": False, "error": "button not found", "timestamp": now.isoformat()}

            text = ((await btn.text_content()) or "").strip().lower()
            disabled = await btn.is_disabled()
            available = (not disabled) and any(w in text for w in AVAILABLE_WORDS)
            log(Fore.GREEN if available else Fore.RED,
                f"[{'+' if available else '-'}] Button: '{text}' -> {'AVAILABLE' if available else 'not available'}")
            return {"available": available, "button_text": text, "timestamp": now.isoformat(),
                    "url": self.page.url}
        except SessionLost:
            return {"available": False, "error": "session_lost", "timestamp": now.isoformat()}
        except Exception as e:
            log(Fore.RED, f"[-] Check error: {e}")
            return {"available": False, "error": str(e), "timestamp": now.isoformat()}

    async def click_reserve_button(self) -> bool:
        try:
            link = await self.page.query_selector(config.booking_link)
            if not link:
                return False
            await link.click()
            await self.page.wait_for_load_state("domcontentloaded")
            log(Fore.GREEN, f"[+] Opened booking page: {self.page.url}")
            return True
        except Exception as e:
            log(Fore.RED, f"[-] Click error: {e}")
            return False
