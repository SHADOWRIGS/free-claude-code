"""Pipeline validator — verify the SMM system is correctly configured.

Runs every component in dry-run / check mode and reports what works,
what's configured, and what needs the owner's attention.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import date


@dataclass
class CheckResult:
    name: str
    ok: bool
    detail: str


@dataclass
class ValidationReport:
    checks: list[CheckResult] = field(default_factory=list)
    date: date = field(default_factory=date.today)

    def add(self, name: str, ok: bool, detail: str) -> None:
        self.checks.append(CheckResult(name=name, ok=ok, detail=detail))

    @property
    def passed(self) -> int:
        return sum(1 for c in self.checks if c.ok)

    @property
    def failed(self) -> int:
        return sum(1 for c in self.checks if not c.ok)

    def summary(self) -> str:
        lines = [
            f"{'=' * 55}",
            f"  ВАЛИДАЦИЯ SMM-ПАЙПЛАЙНА — {self.date.isoformat()}",
            f"{'=' * 55}",
            "",
        ]
        for c in self.checks:
            icon = "OK" if c.ok else "!!"
            lines.append(f"  [{icon}] {c.name}")
            lines.append(f"       {c.detail}")
            lines.append("")
        lines.append(f"  Итого: {self.passed} пройдено, {self.failed} требует внимания")
        lines.append("=" * 55)
        return "\n".join(lines)


def run_validation() -> ValidationReport:
    report = ValidationReport()

    _check_config(report)
    _check_content_generation(report)
    _check_telegram(report)
    _check_vk(report)
    _check_posting_guide(report)
    _check_daily_runner(report)

    return report


def _check_config(report: ValidationReport) -> None:
    from smm.site_config import get_config

    cfg = get_config()

    has_custom = any(
        "shadowrigs.com" not in url and "aliexpress.com" not in url
        for url in cfg.all_base_urls().values()
        if url
    )
    if has_custom:
        report.add("Конфигурация (smm.toml)", True, "Пользовательские URL настроены")
    else:
        report.add(
            "Конфигурация (smm.toml)",
            True,
            "Используются URL по умолчанию — замените на реальные в smm.toml",
        )

    social_set = sum(
        1 for p in ("telegram", "youtube", "tiktok", "vk") if getattr(cfg.social, p, "")
    )
    report.add(
        "Соцсети в конфиге",
        social_set > 0,
        f"{social_set}/4 платформ настроено"
        if social_set
        else "Ни одна платформа не указана в [social]",
    )


def _check_content_generation(report: ValidationReport) -> None:
    try:
        from smm.post_generator import ALL_PLATFORMS
        from smm.ready_posts import generate_ready_posts

        posts = generate_ready_posts(days=1, seed=42, platforms=ALL_PLATFORMS)
        platforms = {p.platform for p in posts}
        report.add(
            "Генерация контента",
            len(posts) > 0,
            f"{len(posts)} постов для {len(platforms)} платформ",
        )
    except Exception as e:
        report.add("Генерация контента", False, f"Ошибка: {e}")


def _check_telegram(report: ValidationReport) -> None:
    token = os.environ.get("TG_BOT_TOKEN", "")
    channel = os.environ.get("TG_CHANNEL_ID", "")
    if token and channel:
        report.add("Telegram API", True, "TG_BOT_TOKEN и TG_CHANNEL_ID установлены")
    else:
        missing = []
        if not token:
            missing.append("TG_BOT_TOKEN")
        if not channel:
            missing.append("TG_CHANNEL_ID")
        report.add(
            "Telegram API",
            False,
            f"Отсутствуют: {', '.join(missing)} — авто-публикация отключена",
        )


def _check_vk(report: ValidationReport) -> None:
    token = os.environ.get("VK_ACCESS_TOKEN", "")
    owner = os.environ.get("VK_OWNER_ID", "")
    if token and owner:
        report.add("VK API", True, "VK_ACCESS_TOKEN и VK_OWNER_ID установлены")
    else:
        missing = []
        if not token:
            missing.append("VK_ACCESS_TOKEN")
        if not owner:
            missing.append("VK_OWNER_ID")
        report.add(
            "VK API",
            False,
            f"Отсутствуют: {', '.join(missing)} — авто-публикация отключена",
        )


def _check_posting_guide(report: ValidationReport) -> None:
    try:
        from smm.post_generator import ALL_PLATFORMS
        from smm.posting_guide import generate_posting_guide
        from smm.ready_posts import generate_ready_posts

        posts = generate_ready_posts(days=1, seed=42, platforms=ALL_PLATFORMS)
        guide = generate_posting_guide(posts)
        report.add(
            "Гайд по публикации",
            len(guide) > 100,
            f"Markdown-гайд: {len(guide)} символов",
        )
    except Exception as e:
        report.add("Гайд по публикации", False, f"Ошибка: {e}")


def _check_daily_runner(report: ValidationReport) -> None:
    try:
        from smm.daily_runner import run_daily

        result = run_daily(seed=42, publish=False)
        report.add(
            "Ежедневный пайплайн",
            result.total_posts > 0,
            f"{result.total_posts} постов, скоринг {result.avg_score:.0f}/100, "
            f"файлов: {len(result.files_created)}",
        )
    except Exception as e:
        report.add("Ежедневный пайплайн", False, f"Ошибка: {e}")
