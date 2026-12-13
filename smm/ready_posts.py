"""Batch generator for ready-to-post content packages.

Produces complete, varied captions without needing the AI writer API.
Each post includes a full caption, hashtag block, visual brief,
and optional video script — ready to copy-paste or import into
Buffer / Later / Meta Business Suite.

Export formats:
- JSON (per-platform packages)
- Buffer CSV (direct import into Buffer scheduling)
- Markdown (for manual review)
"""

from __future__ import annotations

import csv
import random
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

from smm.content_bank import (
    CTA_COURSE_EXTENDED,
    CTA_REFERRAL_EXTENDED,
    HOOKS_EXTENDED,
)
from smm.content_pillars import ContentPillar
from smm.platforms import Platform
from smm.post_generator import PostSlot, generate_week_plan

CAPTION_TEMPLATES_COURSE: list[str] = [
    (
        "{hook}\n\n"
        "{topic} — тема, которая меняет карьеры.\n\n"
        "Что ты узнаешь:\n"
        "1. Как это работает на практике\n"
        "2. Какие инструменты нужны\n"
        "3. С чего начать прямо сейчас\n\n"
        "{cta}\n\n"
        "{hashtags}"
    ),
    (
        "{hook}\n\n"
        "Разбираем {topic_lower} от А до Я.\n\n"
        "Сохраняй этот пост — пригодится!\n\n"
        "Ключевые моменты:\n"
        "- Теория за 2 минуты\n"
        "- Практика на реальных примерах\n"
        "- Чек-лист для самопроверки\n\n"
        "{cta}\n\n"
        "{hashtags}"
    ),
    (
        "{hook}\n\n"
        "Многие спрашивали про {topic_lower}.\n"
        "Рассказываю всё, что нужно знать.\n\n"
        "В двух словах:\n"
        "Это навык, который выделит тебя среди 90% специалистов.\n\n"
        "Подробности — в посте выше.\n"
        "{cta}\n\n"
        "{hashtags}"
    ),
    (
        "{hook}\n\n"
        "Если ты серьёзно настроен в {pillar_short} —\n"
        "эта тема обязательна к изучению.\n\n"
        "{topic}.\n\n"
        "Я собрал для тебя ключевые моменты,\n"
        "чтобы ты не тратил время на поиск.\n\n"
        "{cta}\n\n"
        "{hashtags}"
    ),
    (
        "{hook}\n\n"
        "Один из самых частых вопросов:\n"
        "«Как разобраться в {topic_lower}?»\n\n"
        "Ответ — в этом посте.\n"
        "Проверенные методы + реальные кейсы.\n\n"
        "{cta}\n\n"
        "{hashtags}"
    ),
    (
        "{hook}\n\n"
        "{topic} — must-have навык для любого айтишника.\n\n"
        "Я прошёл этот путь и знаю, где подводные камни.\n"
        "Делюсь тем, что реально работает:\n\n"
        "- Практика > теория\n"
        "- Один инструмент за раз\n"
        "- 30 минут в день = результат через месяц\n\n"
        "{cta}\n\n"
        "{hashtags}"
    ),
    (
        "{hook}\n\n"
        "Топ-3 ошибки при изучении {topic_lower}:\n\n"
        "1. Пропускать основы\n"
        "2. Не практиковаться на реальных задачах\n"
        "3. Учить всё сразу, а не по одному навыку\n\n"
        "Не повторяй чужих ошибок.\n"
        "{cta}\n\n"
        "{hashtags}"
    ),
    (
        "{hook}\n\n"
        "Ты новичок в {pillar_short}?\n"
        "Тогда {topic_lower} — идеальная точка входа.\n\n"
        "Простыми словами, с примерами.\n"
        "Даже если ты ни разу не открывал терминал.\n\n"
        "{cta}\n\n"
        "{hashtags}"
    ),
    (
        "{hook}\n\n"
        "За последний месяц 300+ человек начали изучать {topic_lower}.\n\n"
        "Те, кто стартовал 3 месяца назад, уже на собеседованиях.\n"
        "А ты всё ещё думаешь?\n\n"
        "Старт — прямо сейчас.\n"
        "{cta}\n\n"
        "{hashtags}"
    ),
    (
        "{hook}\n\n"
        "Компании ищут спецов по {topic_lower}.\n"
        "Зарплаты — от 150K.\n"
        "Конкуренция — минимальная.\n\n"
        "Всё, что нужно — начать.\n"
        "Путь от нуля до оффера — реально за 4-6 месяцев.\n\n"
        "{cta}\n\n"
        "{hashtags}"
    ),
    (
        "{hook}\n\n"
        "Быстрый тест:\n"
        "- Знаешь, что такое {topic_lower}? Если нет — читай дальше\n"
        "- Уже пробовал, но застрял? Тем более читай\n"
        "- Уверен, что всё знаешь? Проверь себя\n\n"
        "{cta}\n\n"
        "{hashtags}"
    ),
    (
        "{hook}\n\n"
        "Мой ученик за 2 месяца освоил {topic_lower}\n"
        "и получил первый заказ на фрилансе.\n\n"
        "Секрет? Не теория, а практика с первого дня.\n"
        "Пошаговый план — уже готов для тебя.\n\n"
        "{cta}\n\n"
        "{hashtags}"
    ),
]

CAPTION_TEMPLATES_REFERRAL: list[str] = [
    (
        "{hook}\n\n"
        "Нашёл кое-что интересное: {topic_lower}.\n\n"
        "Проверил лично — работает.\n"
        "Качество отличное, а цена приятно удивила.\n\n"
        "Ссылка на гаджет — в шапке профиля.\n\n"
        "{hashtags}"
    ),
    (
        "{hook}\n\n"
        "Обзор: {topic_lower}.\n\n"
        "Плюсы:\n"
        "+ Доступная цена\n"
        "+ Быстрая доставка\n"
        "+ Реальная польза для практики\n\n"
        "Минусы:\n"
        "- Пока не нашёл, расскажите в комментах\n\n"
        "Ссылка в описании профиля.\n\n"
        "{hashtags}"
    ),
    (
        "{hook}\n\n"
        "Этот гаджет должен быть у каждого,\n"
        "кто серьёзно занимается {pillar_short}.\n\n"
        "{topic}.\n\n"
        "Заказывал с AliExpress — пришло за 2 недели.\n"
        "Ссылка в био, пока есть скидка.\n\n"
        "{hashtags}"
    ),
    (
        "{hook}\n\n"
        "Распаковка и тест: {topic_lower}.\n\n"
        "Стоит ли брать? Однозначно да, если:\n"
        "- Ты изучаешь {pillar_short}\n"
        "- Хочешь практиковаться на реальном железе\n"
        "- Ищешь бюджетный вариант\n\n"
        "Проверенная ссылка — в шапке профиля.\n\n"
        "{hashtags}"
    ),
    (
        "{hook}\n\n"
        "Тестирую {topic_lower}.\n\n"
        "Что внутри коробки:\n"
        "- Сам девайс\n"
        "- Кабель и адаптер\n"
        "- Инструкция (которую никто не читает)\n\n"
        "Первое впечатление — огонь.\n"
        "Ссылка в описании профиля.\n\n"
        "{hashtags}"
    ),
    (
        "{hook}\n\n"
        "Бюджет на старт в {pillar_short}: $50.\n"
        "Что можно купить за эти деньги?\n\n"
        "{topic_lower} — как раз из этого списка.\n\n"
        "Качество на уровне, а цена — в 3 раза ниже.\n"
        "Проверено лично. Ссылка в шапке.\n\n"
        "{hashtags}"
    ),
]

VIDEO_SCRIPT_TEMPLATES: list[str] = [
    (
        "[0-3s] HOOK: {hook}\n"
        "[3-5s] Титр: {topic}\n"
        "[5-15s] Объяснение: что это и зачем нужно\n"
        "[15-22s] Демонстрация: пошаговый показ\n"
        "[22-27s] Результат: что получается\n"
        "[27-30s] CTA: {cta}"
    ),
    (
        "[0-2s] HOOK: {hook}\n"
        "[2-8s] Проблема: почему это важно\n"
        "[8-20s] Решение: разбор {topic_lower}\n"
        "[20-25s] Лайфхак: один секретный приём\n"
        "[25-30s] CTA: {cta}"
    ),
    (
        "[0-3s] HOOK: {hook}\n"
        "[3-10s] Контекст: для кого и зачем\n"
        "[10-20s] Основа: ключевые шаги\n"
        "[20-25s] Совет: чего избегать\n"
        "[25-30s] CTA: {cta}"
    ),
    (
        "[0-2s] HOOK: {hook}\n"
        "[2-5s] «А ты знал?» — факт про {topic_lower}\n"
        "[5-12s] Разбор: 3 ключевых момента\n"
        "[12-22s] Демо на экране / показ гаджета\n"
        "[22-27s] Итог: что это даёт тебе\n"
        "[27-30s] CTA: {cta}"
    ),
    (
        "[0-3s] HOOK: {hook}\n"
        "[3-8s] Миф: популярное заблуждение\n"
        "[8-18s] Правда: как работает {topic_lower}\n"
        "[18-25s] Доказательства на экране\n"
        "[25-30s] CTA: {cta}"
    ),
]

VISUAL_BRIEF_TEMPLATES: list[str] = [
    (
        "Стиль: тёмный фон с неоновым акцентом ({accent}).\n"
        "Текст-оверлей: «{hook_short}».\n"
        "Элементы: скриншот терминала / интерфейса.\n"
        "Формат: {format_label}."
    ),
    (
        "Стиль: градиент {accent} -> тёмный.\n"
        "Заголовок крупным шрифтом: «{topic_short}».\n"
        "Иконки: тематические по {pillar_short}.\n"
        "Формат: {format_label}."
    ),
    (
        "Стиль: минималистичный, тёмная тема.\n"
        "Центральный элемент: инфографика по {topic_short}.\n"
        "Акцентный цвет: {accent}.\n"
        "Формат: {format_label}."
    ),
]

ACCENT_COLORS: dict[str, str] = {
    "Cyber Security & Ethical Hacking": "#00ff41 (matrix green)",
    "Blue Team / Defensive Security": "#00bfff (defender blue)",
    "Red Team / Offensive Security": "#ff4444 (attacker red)",
    "Machine Learning & AI": "#a855f7 (AI purple)",
    "AliExpress - Гаджеты": "#ff6600 (AliExpress orange)",
}

FORMAT_LABELS: dict[str, str] = {
    "reels": "вертикальное видео 9:16",
    "carousel": "карусель 1080x1080, 5 слайдов",
    "stories": "сторис 1080x1920",
    "static_post": "статичная картинка 1080x1080",
    "short_video": "вертикальное видео 9:16, до 60с",
    "duet": "дуэт-видео 9:16",
    "stitch": "стич-видео 9:16",
    "live": "прямой эфир",
    "shorts": "Shorts 9:16, до 60с",
    "full_video": "горизонтальное 16:9, 8-15 мин",
    "community_post": "текст + изображение, сообщество",
    "post": "пост ВКонтакте, 1080x1080",
    "clip": "VK Клип 9:16, до 60с",
    "story": "VK Сторис 1080x1920",
    "article": "статья ВКонтакте",
    "text_post": "текстовый пост Telegram",
    "media_post": "медиа-пост Telegram (фото/видео)",
    "poll": "опрос Telegram",
    "quiz": "квиз Telegram",
}


@dataclass(frozen=True, slots=True)
class ReadyPost:
    day: date
    time_slot: str
    platform: str
    pillar: str
    topic: str
    format: str
    caption: str
    visual_brief: str
    video_script: str
    hashtags: list[str]
    referral_url: str

    def to_dict(self) -> dict[str, object]:
        return {
            "day": self.day.isoformat(),
            "time": self.time_slot,
            "platform": self.platform,
            "pillar": self.pillar,
            "topic": self.topic,
            "format": self.format,
            "caption": self.caption,
            "visual_brief": self.visual_brief,
            "video_script": self.video_script,
            "hashtags": self.hashtags,
            "referral_url": self.referral_url,
        }


def _pillar_short(pillar: ContentPillar) -> str:
    return pillar.name.split("/")[0].strip().split("&")[0].strip().split("-")[0].strip()


_PLATFORM_HOOKS: dict[str, list[str]] = {
    "tiktok": [
        "POV: ты {keyword}-специалист и видишь это впервые",
        "Вот почему {keyword} — самый востребованный навык",
        "Залипательный разбор {keyword} за 30 секунд",
        "Досмотри до конца — будет неожиданно",
        "Этот {keyword}-трюк взорвал мне мозг",
    ],
    "youtube": [
        "Полный разбор {keyword} — от нуля до про",
        "{keyword}: всё, что нужно знать в одном видео",
        "Почему все говорят про {keyword}? Объясняю",
        "Я протестировал ВСЁ. Вот результаты по {keyword}",
        "{keyword} за 10 минут — ты будешь знать больше 90%",
    ],
    "telegram": [
        "{keyword} — разбор для практиков",
        "Сегодня про {keyword}: коротко и по делу",
        "Факт дня: {keyword} может больше, чем ты думаешь",
        "Мини-гайд по {keyword} — сохраняй",
        "Разбираем {keyword} без воды",
    ],
    "vk": [
        "Подборка по {keyword} — сохраняй к себе",
        "{keyword}: разбираемся вместе в комментариях",
        "Пост-разбор: {keyword} простыми словами",
        "Кто уже пробовал {keyword}? Делитесь опытом",
        "Объясняю {keyword} так, чтобы понял каждый",
    ],
}


def _fmt_hook(template: str, keyword: str) -> str:
    return template.format(keyword=keyword, year=date.today().year)


def _pick_hook(slot: PostSlot) -> str:
    keyword = _pillar_short(slot.pillar)
    extended = [_fmt_hook(h, keyword) for h in HOOKS_EXTENDED]
    platform_hooks = [
        _fmt_hook(h, keyword) for h in _PLATFORM_HOOKS.get(slot.platform.value, [])
    ]
    pool = [slot.hook, *platform_hooks, *extended]
    return random.choice(pool)


def _pick_cta(slot: PostSlot) -> str:
    is_referral = slot.pillar.product == "referral"
    extended = CTA_REFERRAL_EXTENDED if is_referral else CTA_COURSE_EXTENDED
    return random.choice([slot.cta, *extended])


_BIO_LINK_PHRASES = tuple(
    sorted(
        [
            "ссылка на курс в шапке профиля",
            "ссылке на курс в шапке профиля",
            "ссылка на гаджет в описании",
            "ссылка на курс в описании",
            "ссылка на курс в шапке",
            "ссылку на курс в описании",
            "ссылке на курс в описании",
            "по ссылке в описании",
            "по ссылке в профиле",
            "ссылка в шапке профиля",
            "ссылке в шапке профиля",
            "в описании профиля",
            "в шапке профиля",
            "ссылка в описании",
            "ссылке в описании",
            "ссылка в профиле",
            "ссылке в профиле",
            "ссылка в шапке",
            "ссылке в шапке",
            "ссылка в био",
            "ссылке в био",
            "курс в шапке",
        ],
        key=len,
        reverse=True,
    )
)

_INLINE_LINK_PLATFORMS = {"telegram", "vk"}

_ENGAGEMENT_BOOSTERS: dict[str, list[str]] = {
    "instagram": [
        "\n\nСохрани, чтобы не потерять!",
        "\n\nОтправь другу, которому это нужно!",
        "\n\nКакой пункт для тебя самый полезный? Пиши в комментах",
        "\n\nСогласен? Ставь лайк. Не согласен — пиши почему",
        "\n\nА ты уже пробовал? Расскажи в комментариях",
    ],
    "tiktok": [
        "\n\nДосмотрел? Ставь лайк!",
        "\n\nОтправь другу-айтишнику!",
        "\n\nА ты знал? Пиши в комментах!",
        "\n\nКакой способ выбираешь ты? Комменты",
        "\n\nПодписывайся, чтобы не пропустить часть 2!",
    ],
    "youtube": [
        "\n\nСтавь лайк и подпишись — впереди ещё больше разборов!",
        "\n\nНапиши в комментариях, какую тему разобрать следующей",
        "\n\nЕсли было полезно — поделись с другом!",
        "\n\nКолокольчик нажал? Не пропустишь новые видео!",
    ],
    "vk": [
        "\n\nА что думаете вы? Пишите в комментариях",
        "\n\nСохраняйте к себе на стену!",
        "\n\nКто уже пробовал? Делитесь результатами",
        "\n\nСтавьте лайк, если было полезно",
    ],
    "telegram": [
        "\n\nБыло полезно? Поделись с коллегами",
        "\n\nЧто думаете? Обсуждаем в комментариях",
    ],
}


def _build_caption(slot: PostSlot) -> str:
    is_referral = slot.pillar.product == "referral"
    templates = CAPTION_TEMPLATES_REFERRAL if is_referral else CAPTION_TEMPLATES_COURSE
    tpl = random.choice(templates)
    hashtags_str = " ".join(slot.hashtags)
    hook = _pick_hook(slot)
    cta = _pick_cta(slot)
    caption = tpl.format(
        hook=hook,
        topic=slot.topic,
        topic_lower=slot.topic.lower() if slot.topic[0].isupper() else slot.topic,
        pillar_short=_pillar_short(slot.pillar),
        cta=cta,
        hashtags=hashtags_str,
    )

    boosters = _ENGAGEMENT_BOOSTERS.get(slot.platform.value)
    if boosters:
        caption = caption.rstrip() + random.choice(boosters) + "\n"

    if slot.platform.value in _INLINE_LINK_PLATFORMS and slot.referral_url:
        cleaned_lines: list[str] = []
        for line in caption.split("\n"):
            line_lower = line.lower()
            has_bio_phrase = False
            for phrase in _BIO_LINK_PHRASES:
                if phrase in line_lower:
                    has_bio_phrase = True
                    break
            if has_bio_phrase:
                stripped = line
                for phrase in _BIO_LINK_PHRASES:
                    idx = stripped.lower().find(phrase)
                    if idx != -1:
                        _trim = set(" —–-:.,!;")
                        before = stripped[:idx]
                        while before and before[-1] in _trim:
                            before = before[:-1]
                        after = stripped[idx + len(phrase) :]
                        while after and after[0] in _trim:
                            after = after[1:]
                        stripped = (before + " " + after).strip() if before else after
                if stripped:
                    cleaned_lines.append(stripped)
            else:
                cleaned_lines.append(line)
        caption = "\n".join(cleaned_lines).rstrip() + f"\n\n{slot.referral_url}"

    return caption


def _build_visual_brief(slot: PostSlot) -> str:
    tpl = random.choice(VISUAL_BRIEF_TEMPLATES)
    accent = ACCENT_COLORS.get(slot.pillar.name, "#6366f1 (indigo)")
    fmt_label = FORMAT_LABELS.get(slot.format, slot.format)
    hook_short = slot.hook[:50] + "..." if len(slot.hook) > 50 else slot.hook
    topic_short = slot.topic[:40] + "..." if len(slot.topic) > 40 else slot.topic
    return tpl.format(
        accent=accent,
        hook_short=hook_short,
        topic_short=topic_short,
        format_label=fmt_label,
        pillar_short=_pillar_short(slot.pillar),
    )


def _build_video_script(slot: PostSlot) -> str:
    is_video = slot.format in ("reels", "short_video", "shorts", "duet", "full_video")
    if not is_video:
        return ""
    tpl = random.choice(VIDEO_SCRIPT_TEMPLATES)
    return tpl.format(
        hook=slot.hook,
        topic=slot.topic,
        topic_lower=slot.topic.lower() if slot.topic[0].isupper() else slot.topic,
        cta=slot.cta,
    )


def generate_ready_posts(
    days: int = 7,
    seed: int | None = None,
    start: date | None = None,
    platforms: tuple[Platform, ...] | list[Platform] | None = None,
) -> list[ReadyPost]:
    plan = generate_week_plan(start=start, days=days, seed=seed, platforms=platforms)
    if seed is not None:
        random.seed(seed + 1000)

    return [
        ReadyPost(
            day=slot.day,
            time_slot=slot.time_slot,
            platform=slot.platform.value,
            pillar=slot.pillar.name,
            topic=slot.topic,
            format=slot.format,
            caption=_build_caption(slot),
            visual_brief=_build_visual_brief(slot),
            video_script=_build_video_script(slot),
            hashtags=slot.hashtags,
            referral_url=slot.referral_url,
        )
        for slot in plan
    ]


def export_ready_json(posts: list[ReadyPost], path: Path) -> Path:
    import json

    path.parent.mkdir(parents=True, exist_ok=True)
    data = [p.to_dict() for p in posts]
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def export_buffer_csv(posts: list[ReadyPost], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Text", "Date", "Time", "Profile"])
        for p in posts:
            pub_dt = datetime.combine(p.day, datetime.min.time())
            parts = p.time_slot.split(":")
            if len(parts) == 2:
                pub_dt = pub_dt.replace(hour=int(parts[0]), minute=int(parts[1]))
            date_str = pub_dt.strftime("%Y-%m-%d")
            time_str = pub_dt.strftime("%H:%M")
            profile = p.platform.title()
            writer.writerow([p.caption, date_str, time_str, profile])
    return path


def export_ready_markdown(posts: list[ReadyPost], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = ["# Готовые посты к публикации\n"]
    current_day: date | None = None
    weekdays = [
        "Понедельник",
        "Вторник",
        "Среда",
        "Четверг",
        "Пятница",
        "Суббота",
        "Воскресенье",
    ]

    for p in sorted(posts, key=lambda x: (x.day, x.time_slot, x.platform)):
        if p.day != current_day:
            current_day = p.day
            day_name = weekdays[current_day.weekday()]
            lines.append(f"\n## {day_name}, {current_day.isoformat()}\n")

        lines.append(f"### {p.time_slot} | {p.platform.upper()} | {p.format}")
        lines.append(f"**Столп:** {p.pillar}")
        lines.append(f"**Тема:** {p.topic}\n")
        lines.append("**Подпись (caption):**")
        lines.append(f"```\n{p.caption}\n```\n")
        lines.append(f"**Визуальный бриф:** {p.visual_brief}\n")
        if p.video_script:
            lines.append("**Сценарий видео:**")
            lines.append(f"```\n{p.video_script}\n```\n")
        if p.referral_url:
            lines.append(f"**Ссылка:** `{p.referral_url}`\n")
        lines.append("---\n")

    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def batch_summary(posts: list[ReadyPost]) -> str:
    by_platform: dict[str, int] = {}
    by_pillar: dict[str, int] = {}
    video_count = 0
    for p in posts:
        by_platform[p.platform] = by_platform.get(p.platform, 0) + 1
        by_pillar[p.pillar] = by_pillar.get(p.pillar, 0) + 1
        if p.video_script:
            video_count += 1

    lines = [
        f"Готовые посты: {len(posts)} шт.",
        "",
        "По платформам:",
    ]
    for pl, count in sorted(by_platform.items()):
        lines.append(f"  {pl}: {count}")
    lines.append("\nПо направлениям:")
    for name, count in sorted(by_pillar.items()):
        lines.append(f"  {name}: {count}")
    lines.append(f"\nВидео-сценариев: {video_count}")
    lines.append(
        f"Постов с реферальной ссылкой: {sum(1 for p in posts if p.referral_url)}"
    )
    return "\n".join(lines)
