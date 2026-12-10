"""Daily posting guide — Markdown document with copy-paste content per platform.

Generates a human-friendly posting guide for platforms that need manual
posting (Instagram, TikTok, YouTube) alongside auto-published summaries
for Telegram and VK. Each post includes the caption, hashtags, visual
brief, and platform-specific instructions.
"""

# ruff: noqa: RUF001

from __future__ import annotations

from datetime import date

from smm.ready_posts import ReadyPost

WEEKDAYS_RU = [
    "Понедельник",
    "Вторник",
    "Среда",
    "Четверг",
    "Пятница",
    "Суббота",
    "Воскресенье",
]

PLATFORM_ICONS: dict[str, str] = {
    "instagram": "IG",
    "tiktok": "TT",
    "youtube": "YT",
    "vk": "VK",
    "telegram": "TG",
}

PLATFORM_TIPS: dict[str, list[str]] = {
    "instagram": [
        "Reels: первые 3 секунды решают всё — начни с хука",
        "Карусели: 5-7 слайдов, первый = обложка с крупным текстом",
        "Stories: добавь опрос или вопрос для вовлечения",
        "Используй Alt-текст для картинок (SEO)",
        "Публикуй в 09:00, 14:00 или 20:00 по МСК",
    ],
    "tiktok": [
        "Первые 1-2 секунды = хук, держи зрителя",
        "Добавь субтитры — 80% смотрят без звука",
        "Duet/Stitch — используй чужой контент для охвата",
        "Trending sounds увеличивают охват в 2-3 раза",
        "Публикуй в 10:00, 15:00 или 21:00 по МСК",
    ],
    "youtube": [
        "Shorts: первые 2 секунды критичны, текст на экране",
        "Полные видео: миниатюра с крупным текстом и лицом",
        "Описание: ключевые слова в первых 2 строках",
        "Пиши таймкоды для длинных видео",
        "Публикуй в 11:00, 16:00 или 22:00 по МСК",
    ],
    "vk": [
        "Клипы: аналог Shorts, до 60 сек с музыкой",
        "Статьи: длинный формат для экспертного контента",
        "Используй VK Donut для монетизации подписчиков",
        "Публикуй в 09:00, 13:00 или 19:00 по МСК",
    ],
    "telegram": [
        "Форматирование: HTML или Markdown для структуры",
        "Кнопки: inline-клавиатура для ссылок и CTA",
        "Время: 08:00, 12:00, 18:00 по МСК — пиковая активность",
    ],
}


def _format_post_block(post: ReadyPost, index: int) -> str:
    icon = PLATFORM_ICONS.get(post.platform, post.platform.upper())
    lines = [
        f"### {icon} Пост #{index} — {post.time_slot} | {post.format}",
        f"**Тема:** {post.topic}",
        f"**Столп:** {post.pillar}",
        "",
        "**Подпись (копируй целиком):**",
        "```",
        post.caption,
        "```",
        "",
    ]
    if post.hashtags:
        lines.append(f"**Хештеги:** {' '.join(post.hashtags)}")
        lines.append("")
    if post.visual_brief:
        lines.append(f"**Визуал:** {post.visual_brief}")
        lines.append("")
    if post.video_script:
        lines.append("**Сценарий видео:**")
        lines.append("```")
        lines.append(post.video_script)
        lines.append("```")
        lines.append("")
    if post.referral_url:
        lines.append(f"**Ссылка:** `{post.referral_url}`")
        lines.append("")
    lines.append("---")
    return "\n".join(lines)


def generate_posting_guide(
    posts: list[ReadyPost],
    *,
    tg_auto: bool = False,
    vk_auto: bool = False,
) -> str:
    if not posts:
        return "# Нет постов для публикации\n"

    today = posts[0].day
    day_name = WEEKDAYS_RU[today.weekday()]

    lines = [
        f"# Гайд по публикации — {day_name}, {today.isoformat()}",
        "",
        "Этот документ содержит готовые посты для всех платформ.",
        "Копируй подписи целиком, следуй визуальным брифам.",
        "",
    ]

    by_platform: dict[str, list[ReadyPost]] = {}
    for p in sorted(posts, key=lambda x: (x.platform, x.time_slot)):
        by_platform.setdefault(p.platform, []).append(p)

    lines.append("## Обзор")
    lines.append("")
    lines.append("| Платформа | Постов | Статус |")
    lines.append("|-----------|--------|--------|")
    for plat_name in ["instagram", "tiktok", "youtube", "vk", "telegram"]:
        count = len(by_platform.get(plat_name, []))
        if count == 0:
            continue
        icon = PLATFORM_ICONS.get(plat_name, plat_name)
        if (plat_name == "telegram" and tg_auto) or (plat_name == "vk" and vk_auto):
            status = "АВТО-ПУБЛИКАЦИЯ"
        else:
            status = "РУЧНАЯ ПУБЛИКАЦИЯ"
        lines.append(f"| {icon} | {count} | {status} |")
    lines.append("")

    manual_platforms = ["instagram", "tiktok", "youtube"]
    if not vk_auto:
        manual_platforms.append("vk")
    if not tg_auto:
        manual_platforms.append("telegram")

    for plat_name in ["instagram", "tiktok", "youtube", "vk", "telegram"]:
        plat_posts = by_platform.get(plat_name, [])
        if not plat_posts:
            continue

        icon = PLATFORM_ICONS.get(plat_name, plat_name)
        is_auto = (plat_name == "telegram" and tg_auto) or (
            plat_name == "vk" and vk_auto
        )

        lines.append(f"## {icon} — {plat_name.upper()}")
        if is_auto:
            lines.append(
                f"*Авто-публикация включена — {len(plat_posts)} постов отправлены.*"
            )
        else:
            lines.append(f"*{len(plat_posts)} постов для ручной публикации.*")
        lines.append("")

        tips = PLATFORM_TIPS.get(plat_name, [])
        if tips and plat_name in manual_platforms:
            lines.append("**Советы:**")
            lines.extend(f"- {tip}" for tip in tips[:3])
            lines.append("")

        for i, post in enumerate(plat_posts, 1):
            lines.append(_format_post_block(post, i))
            lines.append("")

    lines.append("---")
    lines.append(f"*Сгенерировано автоматически. Дата: {date.today().isoformat()}*")

    return "\n".join(lines)


def export_posting_guide(
    posts: list[ReadyPost],
    path: str | None = None,
    *,
    tg_auto: bool = False,
    vk_auto: bool = False,
) -> str:
    from pathlib import Path

    content = generate_posting_guide(posts, tg_auto=tg_auto, vk_auto=vk_auto)
    if path is None:
        today = date.today()
        out = Path("smm_data") / "daily" / today.isoformat() / "posting_guide.md"
    else:
        out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(content, encoding="utf-8")
    return str(out)
