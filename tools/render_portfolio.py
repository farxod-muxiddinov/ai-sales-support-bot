"""Turn the recorded conversations (data/capture.json) into portfolio chat images.

Usage: .venv\\Scripts\\python tools\\render_portfolio.py
Writes portfolio/chat_*.html; render them to PNG with headless Edge.
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "data" / "capture.json").read_text(encoding="utf-8"))
OUT = ROOT / "portfolio"

CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { width: 1600px; height: 1200px; }
body { font-family: "Segoe UI", system-ui, sans-serif; background: #0b1220; color: #e6edf7;
       display: grid; grid-template-columns: 520px 1fr; }
.side { padding: 90px 60px 80px 90px; display: flex; flex-direction: column; gap: 28px;
        background: radial-gradient(700px 600px at 0% 0%, #1d4ed8 0%, transparent 70%); }
.tag { align-self: flex-start; font-size: 22px; letter-spacing: .08em; text-transform: uppercase; color: #7dd3fc;
       border: 2px solid #38bdf8; border-radius: 30px; padding: 8px 20px; }
.side h1 { font-size: 62px; line-height: 1.05; font-weight: 800; }
.side h1 span { color: #38bdf8; }
.side p { font-size: 28px; line-height: 1.4; color: #b6c4da; }
.side ul { list-style: none; display: flex; flex-direction: column; gap: 16px; margin-top: 10px; }
.side li { font-size: 26px; color: #dbe7f7; }
.side .note { margin-top: auto; font-size: 20px; color: #7d8ca5; }
.phone { margin: 60px 80px 60px 20px; border-radius: 36px; overflow: hidden; display: flex; flex-direction: column;
         background: #e6ebee url() ; box-shadow: 0 30px 80px rgba(0,0,0,.45); }
.bar { background: #517da2; color: #fff; padding: 22px 30px; display: flex; align-items: center; gap: 18px; }
.ava { width: 58px; height: 58px; border-radius: 50%; background: #38bdf8; display: grid; place-items: center;
       font-size: 30px; font-weight: 700; color: #0b1220; }
.bar b { font-size: 26px; display: block; } .bar small { font-size: 19px; opacity: .85; }
.chat { flex: 1; padding: 26px 28px; display: flex; flex-direction: column; gap: 14px; justify-content: flex-end;
        background: #cfd9df; overflow: hidden; }
.msg { max-width: 80%; padding: 14px 20px; border-radius: 20px; font-size: var(--fs, 22px); line-height: 1.38;
       white-space: pre-wrap; color: #111; box-shadow: 0 1px 1px rgba(0,0,0,.12); }
.in { align-self: flex-start; background: #fff; border-bottom-left-radius: 6px; }
.out { align-self: flex-end; background: #effdde; border-bottom-right-radius: 6px; }
.admin { align-self: flex-start; background: #fff7e6; border-left: 5px solid #f59e0b; }
.kb { display: flex; flex-wrap: wrap; gap: 8px; padding: 14px 20px 20px; background: #f1f4f6; }
.kb span { flex: 1 1 40%; text-align: center; background: #fff; border-radius: 12px; padding: 12px; font-size: 20px;
           color: #2b5278; box-shadow: 0 1px 1px rgba(0,0,0,.1); }
"""

BUTTONS = {
    "en": ["📝 Book a visit", "💼 Services & prices", "📍 Address & contacts", "🌐 Language"],
    "ru": ["📝 Записаться", "💼 Услуги и цены", "📍 Адрес и контакты", "🌐 Язык"],
}


def mask(text: str) -> str:
    """Hide the real test account's username in admin notifications."""
    return re.sub(r"\(@[\w_]+\)", "(@customer)", text)


def bubbles(steps: list[dict]) -> str:
    out = []
    for s in steps:
        out.append(f'<div class="msg out">{html.escape(s["sent"])}</div>')
        for r in s["replies"]:
            cls = "admin" if r.startswith("🆕") else "in"
            out.append(f'<div class="msg {cls}">{html.escape(mask(r))}</div>')
    return "\n".join(out)


def page(*, title: str, accent: str, intro: str, points: list[str], steps: list[dict], lang: str,
         subtitle: str, font: int) -> str:
    kb = "".join(f"<span>{html.escape(b)}</span>" for b in BUTTONS[lang])
    pts = "".join(f"<li>{html.escape(p)}</li>" for p in points)
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}</style></head>
<body style="--fs:{font}px">
<div class="side">
  <div class="tag">Telegram · AI bot</div>
  <h1>{html.escape(title)}<br><span>{html.escape(accent)}</span></h1>
  <p>{html.escape(intro)}</p>
  <ul>{pts}</ul>
  <div class="note">Real conversation with the demo bot (fictional clinic). Customer username hidden.</div>
</div>
<div class="phone">
  <div class="bar"><div class="ava">L</div><div><b>Lumo Dental · AI assistant</b><small>{html.escape(subtitle)}</small></div></div>
  <div class="chat">{bubbles(steps)}</div>
  <div class="kb">{kb}</div>
</div>
</body></html>"""


def main() -> None:
    en, ru, admin = DATA["en"], DATA["ru"], DATA["admin"]
    pages = {
        "chat_en_ai": page(
            title="Answers from", accent="your own data",
            intro="Prices, services and policies come only from the business's knowledge base.",
            points=["✔ No invented prices or free slots", "✔ Honest when it doesn't know", "✔ Points customers to booking"],
            steps=en[:2], lang="en", subtitle="English", font=25,
        ),
        "chat_en_booking": page(
            title="Chat to", accent="lead in 30 sec",
            intro="A short booking form; the admin gets every request instantly in Telegram.",
            points=["✔ Phone number validation", "✔ Instant admin notification", "✔ /stats and Excel export"],
            steps=en[2:] + admin, lang="en", subtitle="Booking form + admin alert", font=19,
        ),
        "chat_ru": page(
            title="Speaks", accent="Russian & Uzbek",
            intro="The same assistant answers in Russian, Uzbek and English: customers pick their language.",
            points=["✔ 3 languages, one knowledge base", "✔ Localized buttons and forms", "✔ Natural, short replies"],
            steps=ru, lang="ru", subtitle="Русский", font=19,
        ),
    }
    for name, content in pages.items():
        (OUT / f"{name}.html").write_text(content, encoding="utf-8")
        print("wrote", f"portfolio/{name}.html")


if __name__ == "__main__":
    main()
