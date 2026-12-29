# Prenotami slot monitor

    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    playwright install chromium
    copy .env.example .env     # then edit .env
    python main.py

Run with HEADLESS=False. If the site shows its CAPTCHA page, solve it by hand in
the browser window; the bot waits, then continues. The session is saved in
`browser_profile/`, so you usually only solve it once.
