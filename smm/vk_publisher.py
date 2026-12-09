"""VK community publisher — sends ReadyPost content via VK API wall.post.

Requires two env vars:
  VK_ACCESS_TOKEN — community token (or user token with wall.post permission)
  VK_OWNER_ID    — negative community id (-12345) or user id

Usage:
  VK_ACCESS_TOKEN=... VK_OWNER_ID=-12345 uv run python -m smm vk-publish
  VK_ACCESS_TOKEN=... VK_OWNER_ID=-12345 uv run python -m smm vk-publish --dry-run
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path

from smm.platforms import Platform
from smm.ready_posts import ReadyPost, generate_ready_posts

VK_API_VERSION = "5.199"


@dataclass(frozen=True, slots=True)
class VKPublishResult:
    post: ReadyPost
    success: bool
    post_id: int | None = None
    error: str | None = None


def _get_config() -> tuple[str, str]:
    token = os.environ.get("VK_ACCESS_TOKEN", "")
    owner_id = os.environ.get("VK_OWNER_ID", "")
    return token, owner_id


def _api_call(
    token: str,
    method: str,
    params: dict[str, str],
    *,
    timeout: int = 30,
) -> dict[str, object]:
    params = {**params, "access_token": token, "v": VK_API_VERSION}
    url = f"https://api.vk.com/method/{method}"
    data = urllib.parse.urlencode(params).encode()
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read())


def _parse_post_id(data: dict[str, object]) -> int:
    response = data.get("response")
    if not isinstance(response, dict):
        return 0
    for key, val in response.items():
        if key == "post_id" and isinstance(val, int):
            return val
    return 0


def _parse_error(data: dict[str, object]) -> str:
    err = data.get("error")
    if not isinstance(err, dict):
        return ""
    for key, val in err.items():
        if key == "error_msg" and isinstance(val, str):
            return val
    return "Unknown VK API error"


def _format_message(post: ReadyPost) -> str:
    lines: list[str] = []
    lines.append(post.caption)
    if post.referral_url:
        lines.append("")
        lines.append(f"🔗 {post.referral_url}")
    return "\n".join(lines)


def send_post(
    token: str,
    owner_id: str,
    post: ReadyPost,
    *,
    dry_run: bool = False,
) -> VKPublishResult:
    text = _format_message(post)
    if dry_run:
        return VKPublishResult(post=post, success=True, post_id=0)

    params: dict[str, str] = {
        "owner_id": owner_id,
        "message": text,
        "from_group": "1",
    }
    try:
        result = _api_call(token, "wall.post", params)
        post_id = _parse_post_id(result)
        if post_id:
            return VKPublishResult(post=post, success=True, post_id=post_id)
        error_msg = _parse_error(result)
        return VKPublishResult(
            post=post,
            success=False,
            error=error_msg or "No post_id in response",
        )
    except urllib.error.HTTPError as exc:
        return VKPublishResult(post=post, success=False, error=f"HTTP {exc.code}")
    except urllib.error.URLError as exc:
        return VKPublishResult(post=post, success=False, error=str(exc.reason))
    except TimeoutError:
        return VKPublishResult(post=post, success=False, error="Timeout")


def publish_today(
    *,
    dry_run: bool = False,
    delay_seconds: float = 2.0,
) -> list[VKPublishResult]:
    token, owner_id = _get_config()
    if not dry_run and (not token or not owner_id):
        msg = "VK_ACCESS_TOKEN and VK_OWNER_ID must be set"
        raise ValueError(msg)

    posts = generate_ready_posts(
        days=1,
        platforms=[Platform.VK],
        start=date.today(),
    )
    results: list[VKPublishResult] = []
    for post in posts:
        result = send_post(
            token or "dry-run",
            owner_id or "dry-run",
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
) -> list[VKPublishResult]:
    token, owner_id = _get_config()
    if not token or not owner_id:
        msg = "VK_ACCESS_TOKEN and VK_OWNER_ID must be set"
        raise ValueError(msg)

    results: list[VKPublishResult] = []
    for post in posts:
        result = send_post(token, owner_id, post, dry_run=dry_run)
        results.append(result)
        if not dry_run and delay_seconds > 0 and result.success:
            time.sleep(delay_seconds)
    return results


def publish_summary(results: list[VKPublishResult]) -> str:
    ok = sum(1 for r in results if r.success)
    fail = len(results) - ok
    lines = [
        f"VK: опубликовано {ok}/{len(results)} постов",
    ]
    if fail:
        lines.append(f"  Ошибок: {fail}")
        lines.extend(
            f"    - {r.post.topic}: {r.error}" for r in results if not r.success
        )
    return "\n".join(lines)


def export_publish_log(
    results: list[VKPublishResult],
    path: Path,
) -> Path:
    records = [
        {
            "day": r.post.day.isoformat(),
            "time": r.post.time_slot,
            "platform": r.post.platform,
            "topic": r.post.topic,
            "success": r.success,
            "post_id": r.post_id,
            "error": r.error,
            "published_at": datetime.now(UTC).isoformat(),
        }
        for r in results
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(records, ensure_ascii=False, indent=2))
    return path
