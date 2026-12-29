import asyncio
import json
import random
from colorama import Fore, Style, init
from config import config
from login import LoginManager
from scraper import ReservationScraper

init(autoreset=True)


def log(color, msg):
    print(f"{color}{msg}{Style.RESET_ALL}")


def save_result(result: dict, filename="results.json"):
    try:
        try:
            with open(filename, encoding="utf-8") as f:
                data = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            data = []
        data = (data + [result])[-100:]
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        log(Fore.RED, f"[-] Could not save results: {e}")


async def run():
    config.validate()
    lm = LoginManager()
    try:
        await lm.initialize_browser()
        if not await lm.login():
            log(Fore.RED, "[!] Login failed. Exiting.")
            await lm.take_screenshot("login_failed.png")
            return

        scraper = ReservationScraper(lm.page)
        if not await scraper.navigate_to_services():
            await lm.take_screenshot("nav_failed.png")
            return

        log(Fore.YELLOW, f"[*] Monitoring service {config.SERVICE_ID} every ~{config.CHECK_INTERVAL}s (Ctrl+C to stop)")
        n = 0
        while True:
            n += 1
            log(Fore.MAGENTA, f"[CHECK #{n}]")
            result = await scraper.check_reservation_available()
            save_result(result)

            if result.get("error") == "session_lost":
                log(Fore.YELLOW, "[*] Session expired, logging in again...")
                if not await lm.login():
                    break
            elif result.get("available"):
                log(Fore.GREEN, "=" * 50)
                log(Fore.GREEN, "[!!!] SLOT AVAILABLE - opening booking page")
                log(Fore.GREEN, "=" * 50)
                await lm.take_screenshot("reservation_found.png")
                if await scraper.click_reserve_button():
                    await lm.take_screenshot("booking_page.png")
                    # Keep the browser open so YOU can finish the booking.
                    await asyncio.to_thread(input, "Finish the booking in the browser, then press Enter here to close... ")
                    break

            wait = config.CHECK_INTERVAL + random.randint(0, 30)
            log(Fore.YELLOW, f"[*] Next check in {wait}s\n")
            await asyncio.sleep(wait)
    finally:
        await lm.close()


if __name__ == "__main__":
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        print("\nStopped by user")
