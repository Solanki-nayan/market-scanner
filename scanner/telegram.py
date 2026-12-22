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


def _post(cfg: Config, text: str, parse_html: bool = True, chat_id: str = None) -> None:
    payload = {"chat_id": chat_id or cfg.telegram_chat_id, "text": text, "disable_web_page_preview": True}
    if parse_html:
        payload["parse_mode"] = "HTML"
    last = "no attempt made"
    for attempt in range(5):
        try:
            r = requests.post(API.format(token=cfg.telegram_token, method="sendMessage"), json=payload, timeout=30)
        except requests.RequestException as exc:      # connection reset / timeout: transient, wait and retry
            last = f"network error: {exc}"
            time.sleep(min(2 ** attempt * 2, 20))
            continue
        if r.status_code == 429:
            last = "rate limited"
            time.sleep(int(r.json().get("parameters", {}).get("retry_after", 5)) + 1)
            continue
        if r.status_code >= 500:
            last = f"Telegram server error {r.status_code}"
            time.sleep(min(2 ** attempt * 2, 20))
            continue
        if r.status_code == 400 and parse_html:  # markup problem: resend as plain text
            return _post(cfg, strip_html(text), parse_html=False, chat_id=chat_id)
        if not r.ok:
            raise RuntimeError(f"Telegram error {r.status_code}: {r.text[:200]}")
        return
    raise RuntimeError(f"Telegram delivery gave up after 5 attempts ({last})")


def split_message(text: str, limit: int = 3900) -> list[str]:
    """Telegram rejects messages over 4096 characters ("message is too long"). Cut at line breaks so the HTML tags
    (which never span lines in our reports) stay balanced; a single over-long line is cut hard as a last resort."""
    if len(text) <= limit:
        return [text]
    out, cur = [], ""
    for line in text.split("\n"):
        while len(line) > limit:
            if cur:
                out.append(cur); cur = ""
            out.append(line[:limit]); line = line[limit:]
        if cur and len(cur) + len(line) + 1 > limit:
            out.append(cur); cur = line
        else:
            cur = f"{cur}\n{line}" if cur else line
    if cur:
        out.append(cur)
    return out


def is_configured(cfg: Config) -> bool:
    return bool(cfg.telegram_token and cfg.telegram_targets)


def _broadcast(cfg: Config, text: str, parse_html: bool = True) -> None:
    """Send to every target. One failing target (e.g. channel without admin rights) does not stop the others."""
    errors = []
    for target in cfg.telegram_targets:
        try:
            _post(cfg, text, parse_html, chat_id=target)
        except Exception as exc:
            errors.append(f"{target}: {exc}")
    if errors:
        raise RuntimeError("Telegram delivery failed for: " + "; ".join(errors))


def send_plain(text: str, cfg: Config, limit: int = 3800) -> int:
    """Send already-plain text (e.g. reports/latest.md) in message-sized chunks. Returns chunks sent."""
    chunks, cur = [], ""
    for block in text.strip().split("\n\n"):
        block = block[: limit - 4] + " ..." if len(block) > limit else block
        if cur and len(cur) + len(block) + 2 > limit:
            chunks.append(cur)
            cur = block
        else:
            cur = f"{cur}\n\n{block}" if cur else block
    if cur:
        chunks.append(cur)
    for c in chunks:
        _broadcast(cfg, c, parse_html=False)
        time.sleep(0.5)
    return len(chunks)


def send_messages(messages: list, cfg: Config, dry_run: bool = False) -> None:
    if dry_run or not is_configured(cfg):
        if not dry_run:
            print("[telegram] TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID not set: printing instead of sending")
        for m in messages:
            print("-" * 64)
            print(strip_html(m))
        print("-" * 64)
        return
    for m in messages:
        for part in split_message(m):
            _broadcast(cfg, part)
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
