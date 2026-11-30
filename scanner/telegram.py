"""Telegram delivery (free Bot API). Falls back to printing when no token/chat id is configured."""
from __future__ import annotations

import html
import re
import time

import requests

from .config import Config

API = "https://api.telegram.org/bot{token}/{method}"


def strip_html(text: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", text))


def _post(cfg: Config, text: str, parse_html: bool = True) -> None:
    payload = {"chat_id": cfg.telegram_chat_id, "text": text, "disable_web_page_preview": True}
    if parse_html:
        payload["parse_mode"] = "HTML"
    for attempt in range(3):
        r = requests.post(API.format(token=cfg.telegram_token, method="sendMessage"), json=payload, timeout=30)
        if r.status_code == 429:
            time.sleep(int(r.json().get("parameters", {}).get("retry_after", 5)) + 1)
            continue
        if r.status_code == 400 and parse_html:  # markup problem: resend as plain text
            return _post(cfg, strip_html(text), parse_html=False)
        if not r.ok:
            raise RuntimeError(f"Telegram error {r.status_code}: {r.text[:200]}")
        return
    raise RuntimeError("Telegram rate limit: gave up after 3 attempts")


def send_messages(messages: list, cfg: Config, dry_run: bool = False) -> None:
    if dry_run or not cfg.telegram_token or not cfg.telegram_chat_id:
        if not dry_run:
            print("[telegram] TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID not set: printing instead of sending")
        for m in messages:
            print("-" * 64)
            print(strip_html(m))
        print("-" * 64)
        return
    for m in messages:
        _post(cfg, m)
        time.sleep(0.5)


def print_chat_ids(cfg: Config) -> None:
    """Helper: message your bot once in Telegram, then run `python -m scanner.main chatid`."""
    if not cfg.telegram_token:
        print("Set TELEGRAM_BOT_TOKEN first.")
        return
    r = requests.get(API.format(token=cfg.telegram_token, method="getUpdates"), timeout=20)
    seen = {}
    for u in r.json().get("result", []):
        chat = (u.get("message") or u.get("channel_post") or {}).get("chat") or {}
        if chat.get("id") is not None:
            seen[chat["id"]] = chat.get("title") or chat.get("username") or chat.get("first_name") or ""
    if not seen:
        print("No chats found. Open your bot in Telegram, press Start / send any message, then run this again.")
    for cid, label in seen.items():
        print(f"chat id: {cid}   ({label})")
