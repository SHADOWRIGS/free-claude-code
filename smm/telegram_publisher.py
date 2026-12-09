"""Telegram channel publisher — sends ReadyPost content via Bot API.

Requires two env vars:
  TG_BOT_TOKEN   — token from @BotFather
  TG_CHANNEL_ID  — channel username (@mychannel) or numeric id (-100...)

Usage:
  TG_BOT_TOKEN=... TG_CHANNEL_ID=@mychannel uv run python -m smm tg-publish
  TG_BOT_TOKEN=... TG_CHANNEL_ID=@mychannel uv run python -m smm tg-publish --dry-run
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path

from smm.platforms import Platform
from smm.ready_posts import ReadyPost, generate_ready_posts


@dataclass(frozen=True, slots=True)
class PublishResult:
    post: ReadyPost
    success: bool
    message_id: int | None = None
    error: str | None = None


def _get_config() -> tuple[str, str]:
    token = os.environ.get("TG_BOT_TOKEN", "")
    channel = os.environ.get("TG_CHANNEL_ID", "")
    return token, channel


def _parse_message_id(data: dict[str, object]) -> int:
    msg = data.get("result")
    if not isinstance(msg, dict):
        return 0
    for key, val in msg.items():
        if key == "message_id" and isinstance(val, int):
            return val
    return 0


def _api_call(
    token: str,
    method: str,
    payload: dict[str, object],
    *,
    timeout: int = 30,
) -> dict[str, object]:
    url = f"https://api.telegram.org/bot{token}/{method}"
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read())


def _format_message(post: ReadyPost) -> str:
    lines: list[str] = []
    lines.append(post.caption)
    if post.referral_url:
        lines.append("")
        lines.append(f"🔗 {post.referral_url}")
    return "\n".join(lines)


def send_post(
    token: str,
    channel_id: str,
    post: ReadyPost,
    *,
    dry_run: bool = False,
) -> PublishResult:
    text = _format_message(post)
    if dry_run:
        return PublishResult(post=post, success=True, message_id=0)

    payload: dict[str, object] = {
        "chat_id": channel_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": False,
    }
    try:
        result = _api_call(token, "sendMessage", payload)
        if result.get("ok"):
            mid = _parse_message_id(result)
            return PublishResult(post=post, success=True, message_id=mid)
        return PublishResult(
            post=post,
            success=False,
            error=str(result.get("description", "Unknown error")),
        )
    except urllib.error.HTTPError as exc:
        return PublishResult(post=post, success=False, error=f"HTTP {exc.code}")
    except urllib.error.URLError as exc:
        return PublishResult(post=post, success=False, error=str(exc.reason))
    except TimeoutError:
        return PublishResult(post=post, success=False, error="Timeout")


def publish_today(
    *,
    dry_run: bool = False,
    delay_seconds: float = 2.0,
) -> list[PublishResult]:
    token, channel_id = _get_config()
    if not dry_run and (not token or not channel_id):
        msg = "TG_BOT_TOKEN and TG_CHANNEL_ID must be set"
        raise ValueError(msg)

    posts = generate_ready_posts(
        days=1,
        platforms=[Platform.TELEGRAM],
        start=date.today(),
    )
    results: list[PublishResult] = []
    for post in posts:
        result = send_post(
            token or "dry-run",
            channel_id or "dry-run",
            post,
            dry_run=dry_run,
        )
        results.append(result)
        if not dry_run and delay_seconds > 0 and result.success:
            time.sleep(delay_seconds)
    return results


def publish_batch(
    posts: list[ReadyPost],
    *,
    dry_run: bool = False,
    delay_seconds: float = 2.0,
) -> list[PublishResult]:
    token, channel_id = _get_config()
    if not token or not channel_id:
        msg = "TG_BOT_TOKEN and TG_CHANNEL_ID must be set"
        raise ValueError(msg)

    results: list[PublishResult] = []
    for post in posts:
        result = send_post(token, channel_id, post, dry_run=dry_run)
        results.append(result)
        if not dry_run and delay_seconds > 0 and result.success:
            time.sleep(delay_seconds)
    return results


def publish_summary(results: list[PublishResult]) -> str:
    ok = sum(1 for r in results if r.success)
    fail = len(results) - ok
    lines = [
        f"Telegram: отправлено {ok}/{len(results)} постов",
    ]
    if fail:
        lines.append(f"  Ошибок: {fail}")
        lines.extend(
            f"    - {r.post.topic}: {r.error}" for r in results if not r.success
        )
    return "\n".join(lines)


def export_publish_log(
    results: list[PublishResult],
    path: Path,
) -> Path:
    records = [
        {
            "day": r.post.day.isoformat(),
            "time": r.post.time_slot,
            "platform": r.post.platform,
            "topic": r.post.topic,
            "success": r.success,
            "message_id": r.message_id,
            "error": r.error,
            "published_at": datetime.now(UTC).isoformat(),
        }
        for r in results
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(records, ensure_ascii=False, indent=2))
    return path
