# ruff: noqa: RUF001
"""Quickstart — single command to generate a full content pack and show next steps.

Runs the full pipeline, produces ready-to-paste messages for each platform,
validates the setup, and prints actionable instructions for the owner.
"""

from __future__ import annotations

import os
from datetime import UTC, date, datetime
from pathlib import Path

from smm.daily_runner import DailyReport, run_daily
from smm.validate import run_validation


def _status_icon(ok: bool) -> str:
    return "[OK]" if ok else "[!!]"


def _check_env_tokens() -> dict[str, bool]:
    return {
        "TG_BOT_TOKEN": bool(os.environ.get("TG_BOT_TOKEN", "")),
        "TG_CHANNEL_ID": bool(os.environ.get("TG_CHANNEL_ID", "")),
        "VK_ACCESS_TOKEN": bool(os.environ.get("VK_ACCESS_TOKEN", "")),
        "VK_OWNER_ID": bool(os.environ.get("VK_OWNER_ID", "")),
    }


def run_quickstart(
    out_dir: Path | None = None,
    seed: int | None = None,
) -> tuple[DailyReport, str]:
    """Run the full quickstart flow and return (report, summary_text)."""
    today = date.today()
    now_ts = datetime.now(tz=UTC).strftime("%H:%M UTC")

    if out_dir is None:
        out_dir = Path("smm_data") / "quickstart" / today.isoformat()

    report = run_daily(seed=seed, out_dir=out_dir)

    validation = run_validation()

    tokens = _check_env_tokens()
    tg_ready = tokens["TG_BOT_TOKEN"] and tokens["TG_CHANNEL_ID"]
    vk_ready = tokens["VK_ACCESS_TOKEN"] and tokens["VK_OWNER_ID"]

    lines: list[str] = [
        "",
        "=" * 60,
        "  QUICKSTART — SMM-АВТОМАТИЗАЦИЯ",
        f"  {today.isoformat()} {now_ts}",
        "=" * 60,
        "",
        "  1. КОНТЕНТ-ПАКЕТ СГЕНЕРИРОВАН",
        f"     Постов: {report.total_posts} на 5 платформ",
        f"     Скоринг: {report.avg_score:.1f}/100",
        f"     Лучший: [{report.top_post_score}] {report.top_post_platform}"
        f" — {report.top_post_topic}",
        "",
        "  2. СТАТУС ПОДКЛЮЧЕНИЙ",
        f"     {_status_icon(tg_ready)} Telegram"
        f" {'подключён' if tg_ready else 'не настроен'}",
        f"     {_status_icon(vk_ready)} VK"
        f" {'подключён' if vk_ready else 'не настроен'}",
        f"     {_status_icon(True)} Instagram  (ручная публикация — гайд готов)",
        f"     {_status_icon(True)} TikTok     (ручная публикация — гайд готов)",
        f"     {_status_icon(True)} YouTube    (ручная публикация — гайд готов)",
        "",
        "  3. ВАЛИДАЦИЯ",
        f"     Пройдено: {validation.passed} / Требует внимания: {validation.failed}",
        "",
        "  4. ФАЙЛЫ ГОТОВЫ",
    ]

    lines.extend(f"     {f}" for f in report.files_created)

    lines.append("")
    lines.append("  5. ЧТО ДЕЛАТЬ ПРЯМО СЕЙЧАС")
    lines.append("  " + "-" * 40)

    step = 1
    if not tg_ready:
        lines.append(f"  {step}. Создать Telegram-канал + бота через @BotFather")
        lines.append("     Затем:")
        lines.append("       export TG_BOT_TOKEN='ваш_токен'")
        lines.append("       export TG_CHANNEL_ID='@ваш_канал'")
        lines.append("       uv run python -m smm tg-publish")
        step += 1

    if not vk_ready:
        lines.append(f"  {step}. Создать сообщество ВКонтакте + получить токен")
        lines.append("     Затем:")
        lines.append("       export VK_ACCESS_TOKEN='ваш_токен'")
        lines.append("       export VK_OWNER_ID='-ваш_group_id'")
        lines.append("       uv run python -m smm vk-publish")
        step += 1

    lines.append(f"  {step}. Открыть гайд по публикации и скопировать посты:")
    guide_file = next((f for f in report.files_created if "posting_guide" in f), None)
    if guide_file:
        lines.append(f"     {guide_file}")
    step += 1

    lines.append(f"  {step}. Для авто-публикации каждый день:")
    lines.append("     uv run python -m smm daily --publish")
    step += 1

    lines.append(f"  {step}. GitHub Actions запускает это автоматически каждый день.")
    lines.append("     Добавьте секреты в GitHub: TG_BOT_TOKEN, TG_CHANNEL_ID,")
    lines.append("     VK_ACCESS_TOKEN, VK_OWNER_ID")

    lines.append("")
    lines.append("=" * 60)

    summary = "\n".join(lines)
    return report, summary
