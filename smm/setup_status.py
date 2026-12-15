# ruff: noqa: RUF001
"""Setup status checker — reports what is configured and what is missing.

Checks environment variables, smm.toml config, and social platform
readiness to produce an actionable list of what the user needs to
configure before the SMM system can publish real content.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

from smm.site_config import get_config


@dataclass(frozen=True, slots=True)
class StatusItem:
    category: str
    name: str
    status: str
    detail: str


@dataclass(frozen=True, slots=True)
class SetupStatus:
    items: tuple[StatusItem, ...]
    ready_count: int
    total_count: int

    @property
    def ready_pct(self) -> int:
        return (
            round(self.ready_count / self.total_count * 100) if self.total_count else 0
        )

    @property
    def blocking(self) -> tuple[StatusItem, ...]:
        return tuple(i for i in self.items if i.status == "missing")

    @property
    def configured(self) -> tuple[StatusItem, ...]:
        return tuple(i for i in self.items if i.status == "ok")


def check_setup() -> SetupStatus:
    cfg = get_config()
    items: list[StatusItem] = []

    tg_token = os.environ.get("TG_BOT_TOKEN", "")
    items.append(
        StatusItem(
            category="API",
            name="Telegram Bot Token",
            status="ok" if tg_token else "missing",
            detail="TG_BOT_TOKEN в переменных окружения"
            if tg_token
            else "Установите TG_BOT_TOKEN для авто-публикации в Telegram",
        )
    )

    tg_channel = os.environ.get("TG_CHANNEL_ID", "")
    items.append(
        StatusItem(
            category="API",
            name="Telegram Channel ID",
            status="ok" if tg_channel else "missing",
            detail=f"TG_CHANNEL_ID = {tg_channel}"
            if tg_channel
            else "Установите TG_CHANNEL_ID (например @mychannel)",
        )
    )

    vk_token = os.environ.get("VK_ACCESS_TOKEN", "")
    items.append(
        StatusItem(
            category="API",
            name="VK Access Token",
            status="ok" if vk_token else "missing",
            detail="VK_ACCESS_TOKEN установлен"
            if vk_token
            else "Установите VK_ACCESS_TOKEN для авто-публикации в VK",
        )
    )

    vk_owner = os.environ.get("VK_OWNER_ID", "")
    items.append(
        StatusItem(
            category="API",
            name="VK Owner ID",
            status="ok" if vk_owner else "missing",
            detail=f"VK_OWNER_ID = {vk_owner}"
            if vk_owner
            else "Установите VK_OWNER_ID (ID сообщества со знаком минус)",
        )
    )

    social_checks = [
        ("YouTube", cfg.social.youtube),
        ("TikTok", cfg.social.tiktok),
        ("Instagram", cfg.social.instagram),
        ("VK", cfg.social.vk),
        ("Telegram", cfg.social.telegram),
    ]
    for platform, url in social_checks:
        items.append(
            StatusItem(
                category="Аккаунты",
                name=f"{platform} профиль",
                status="ok" if url else "missing",
                detail=url if url else f"Укажите URL {platform} в smm.toml [social]",
            )
        )

    course_urls = cfg.courses.by_pillar_label()
    for label, url in course_urls.items():
        is_placeholder = "example.com" in url or "shadowrigs.com/courses" in url
        items.append(
            StatusItem(
                category="Курсы",
                name=label,
                status="ok" if url and not is_placeholder else "missing",
                detail=url
                if url and not is_placeholder
                else "Укажите реальный URL курса в smm.toml [courses]",
            )
        )

    ref_urls = cfg.referral.by_pillar_label()
    for label, url in ref_urls.items():
        is_placeholder = "aliexpress.com/store/shadowrigs" in url
        items.append(
            StatusItem(
                category="Реферальные ссылки",
                name=label,
                status="ok" if url and not is_placeholder else "missing",
                detail=url
                if url and not is_placeholder
                else "Укажите реальную реферальную ссылку в smm.toml [referral]",
            )
        )

    toml_exists = Path("smm.toml").is_file()
    items.append(
        StatusItem(
            category="Конфиг",
            name="smm.toml",
            status="ok" if toml_exists else "missing",
            detail="Конфигурация загружена"
            if toml_exists
            else "Создайте smm.toml в корне проекта для кастомизации",
        )
    )

    ready = sum(1 for i in items if i.status == "ok")
    return SetupStatus(items=tuple(items), ready_count=ready, total_count=len(items))


def setup_summary(status: SetupStatus) -> str:
    lines = [
        f"Статус настройки SMM: {status.ready_count}/{status.total_count} "
        f"({status.ready_pct}% готово)",
        "",
    ]
    if status.blocking:
        lines.append("Нужно настроить:")
        for item in status.blocking:
            lines.append(f"  [{item.category}] {item.name}")
            lines.append(f"    → {item.detail}")
        lines.append("")
    if status.configured:
        lines.append("Настроено:")
        lines.extend(f"  ✓ {item.name}" for item in status.configured)
    return "\n".join(lines)


def export_setup_json(status: SetupStatus, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "ready_count": status.ready_count,
        "total_count": status.total_count,
        "ready_pct": status.ready_pct,
        "items": [
            {
                "category": i.category,
                "name": i.name,
                "status": i.status,
                "detail": i.detail,
            }
            for i in status.items
        ],
        "blocking": [{"name": i.name, "detail": i.detail} for i in status.blocking],
    }
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2))
    return path
