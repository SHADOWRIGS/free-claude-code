"""HTML daily report — visual summary of the day's content pipeline.

Renders a DailyReport into a self-contained HTML file with:
- Overview stats (posts, avg score, platforms)
- Platform breakdown with progress bars
- Pillar distribution chart
- Funnel stage breakdown
- Publishing status (TG/VK auto, manual platforms)
- File listing
"""

# ruff: noqa: RUF001

from __future__ import annotations

from pathlib import Path

from smm.daily_runner import DailyReport


def _pillar_color(name: str) -> str:
    colors = {
        "Cyber Security": "#ef4444",
        "Blue Team": "#3b82f6",
        "Red Team": "#f97316",
        "Machine Learning": "#a855f7",
        "AliExpress": "#22c55e",
    }
    for key, color in colors.items():
        if key in name:
            return color
    return "#6b7280"


def _stage_color(stage: str) -> str:
    colors = {
        "tofu": "#22c55e",
        "mofu": "#eab308",
        "bofu": "#ef4444",
    }
    return colors.get(stage.lower(), "#6b7280")


def render_daily_report_html(report: DailyReport) -> str:
    platform_rows = ""
    for pd in report.platforms:
        bar_width = min(pd.post_count * 33, 100)
        platform_rows += (
            f'<tr><td class="plat-name">{pd.platform}</td>'
            f"<td>{pd.post_count}</td>"
            f'<td><div class="bar" style="width:{bar_width}%"></div></td>'
            f"<td>{pd.avg_score:.0f}</td>"
            f'<td class="slots">{", ".join(pd.time_slots)}</td></tr>\n'
        )

    pillar_items = ""
    total_pillar = sum(report.by_pillar.values()) or 1
    for name, count in sorted(report.by_pillar.items()):
        pct = count / total_pillar * 100
        color = _pillar_color(name)
        pillar_items += (
            f'<div class="pillar-row">'
            f'<span class="pillar-label">{name}</span>'
            f'<div class="pillar-bar-bg">'
            f'<div class="pillar-bar" style="width:{pct:.0f}%;background:{color}"></div>'
            f"</div>"
            f'<span class="pillar-count">{count}</span>'
            f"</div>\n"
        )

    stage_items = ""
    total_stage = sum(report.by_stage.values()) or 1
    for stage, count in sorted(report.by_stage.items()):
        pct = count / total_stage * 100
        color = _stage_color(stage)
        stage_items += (
            f'<div class="stage-row">'
            f'<span class="stage-label">{stage.upper()}</span>'
            f'<div class="stage-bar-bg">'
            f'<div class="stage-bar" style="width:{pct:.0f}%;background:{color}"></div>'
            f"</div>"
            f'<span class="stage-count">{count}</span>'
            f"</div>\n"
        )

    publish_section = ""
    if report.tg_published or report.tg_failed:
        tg_status = "ok" if not report.tg_failed else "warn"
        publish_section += (
            f'<div class="pub-card {tg_status}">'
            f"<h3>Telegram</h3>"
            f'<div class="pub-stat">{report.tg_published} отправлено</div>'
        )
        if report.tg_failed:
            publish_section += f'<div class="pub-err">{report.tg_failed} ошибок</div>'
        publish_section += "</div>\n"

    if report.vk_published or report.vk_failed:
        vk_status = "ok" if not report.vk_failed else "warn"
        publish_section += (
            f'<div class="pub-card {vk_status}">'
            f"<h3>VK</h3>"
            f'<div class="pub-stat">{report.vk_published} опубликовано</div>'
        )
        if report.vk_failed:
            publish_section += f'<div class="pub-err">{report.vk_failed} ошибок</div>'
        publish_section += "</div>\n"

    files_list = ""
    for f in report.files_created:
        files_list += f"<li>{f}</li>\n"

    return f"""\
<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SMM Report — {report.run_date.isoformat()}</title>
<style>
:root {{
  --bg: #0f172a; --surface: #1e293b; --border: #334155;
  --fg: #f1f5f9; --muted: #94a3b8; --accent: #38bdf8;
  --ok: #22c55e; --warn: #f97316; --err: #ef4444;
  font-family: system-ui, -apple-system, sans-serif;
}}
* {{ margin:0; padding:0; box-sizing:border-box }}
body {{ background:var(--bg); color:var(--fg); padding:24px; max-width:900px; margin:0 auto }}
h1 {{ font-size:1.5rem; margin-bottom:4px }}
.subtitle {{ color:var(--muted); margin-bottom:24px }}
.grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:16px; margin-bottom:24px }}
.card {{ background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:20px }}
.card h2 {{ font-size:.75rem; color:var(--muted); text-transform:uppercase; letter-spacing:.05em; margin-bottom:8px }}
.card .big {{ font-size:2rem; font-weight:700; color:var(--accent) }}
.card .label {{ font-size:.85rem; color:var(--muted) }}
table {{ width:100%; border-collapse:collapse; margin-bottom:24px }}
th {{ text-align:left; font-size:.75rem; color:var(--muted); text-transform:uppercase; padding:8px; border-bottom:1px solid var(--border) }}
td {{ padding:8px; border-bottom:1px solid var(--border); font-size:.9rem }}
.plat-name {{ font-weight:600 }}
.bar {{ height:6px; background:var(--accent); border-radius:3px }}
.slots {{ color:var(--muted); font-size:.8rem }}
.section {{ margin-bottom:24px }}
.section h2 {{ font-size:1rem; margin-bottom:12px }}
.pillar-row,.stage-row {{ display:flex; align-items:center; gap:8px; margin-bottom:6px }}
.pillar-label,.stage-label {{ width:200px; font-size:.85rem; white-space:nowrap; overflow:hidden; text-overflow:ellipsis }}
.pillar-bar-bg,.stage-bar-bg {{ flex:1; height:8px; background:var(--border); border-radius:4px; overflow:hidden }}
.pillar-bar,.stage-bar {{ height:100%; border-radius:4px; transition:width .3s }}
.pillar-count,.stage-count {{ width:30px; text-align:right; font-size:.85rem; color:var(--muted) }}
.pub-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:12px; margin-bottom:24px }}
.pub-card {{ background:var(--surface); border-radius:10px; padding:16px; border-left:4px solid var(--border) }}
.pub-card.ok {{ border-left-color:var(--ok) }}
.pub-card.warn {{ border-left-color:var(--warn) }}
.pub-card h3 {{ font-size:.9rem; margin-bottom:4px }}
.pub-stat {{ font-size:1.3rem; font-weight:700 }}
.pub-err {{ color:var(--err); font-size:.85rem }}
.files {{ background:var(--surface); border-radius:10px; padding:16px }}
.files h2 {{ font-size:1rem; margin-bottom:8px }}
.files li {{ font-size:.8rem; color:var(--muted); margin-left:16px; margin-bottom:2px }}
.top-post {{ background:var(--surface); border-radius:10px; padding:16px; margin-bottom:24px; border-left:4px solid var(--accent) }}
.top-post .score {{ font-size:1.5rem; font-weight:700; color:var(--accent) }}
</style>
</head>
<body>
<h1>Ежедневный контент-отчёт</h1>
<p class="subtitle">{report.run_date.isoformat()} &middot; {report.run_ts}</p>

<div class="grid">
  <div class="card"><h2>Всего постов</h2><div class="big">{report.total_posts}</div></div>
  <div class="card"><h2>Средний скоринг</h2><div class="big">{report.avg_score:.0f}</div><div class="label">из 100</div></div>
  <div class="card"><h2>Платформ</h2><div class="big">{len(report.platforms)}</div></div>
  <div class="card"><h2>Направлений</h2><div class="big">{len(report.by_pillar)}</div></div>
</div>

<div class="top-post">
  <h2>Лучший пост дня</h2>
  <div class="score">{report.top_post_score}/100</div>
  <div>{report.top_post_platform} &mdash; {report.top_post_topic}</div>
</div>

<div class="section">
<h2>Платформы</h2>
<table>
<tr><th>Платформа</th><th>Постов</th><th>Прогресс</th><th>Скоринг</th><th>Слоты</th></tr>
{platform_rows}
</table>
</div>

<div class="section">
<h2>Направления</h2>
{pillar_items}
</div>

<div class="section">
<h2>Воронка</h2>
{stage_items}
</div>

{f'<div class="section"><h2>Авто-публикация</h2><div class="pub-grid">{publish_section}</div></div>' if publish_section else ""}

<div class="grid" style="margin-bottom:24px">
  <div class="card"><h2>Оптимизация времени</h2><div class="big">{report.schedule_suggestions}</div><div class="label">постов можно перенести</div></div>
  <div class="card"><h2>Репёрпоз</h2><div class="big">{report.repurposed_count}</div><div class="label">адаптаций контента</div></div>
  <div class="card"><h2>Чеклист запуска</h2><div class="big">{report.checklist_ready}/{report.checklist_total}</div><div class="label">готово</div></div>
</div>

<div class="grid" style="margin-bottom:24px">
  <div class="card"><h2>Комплаенс</h2><div class="big">{report.compliance_rules}</div><div class="label">правил проверки</div></div>
  <div class="card"><h2>Воронки</h2><div class="big">{report.funnel_stages}</div><div class="label">этапов конверсии</div></div>
  <div class="card"><h2>A/B темы</h2><div class="big">{report.ab_topic_pairs}</div><div class="label">пар для тестирования</div></div>
</div>

<div class="grid" style="margin-bottom:24px">
  <div class="card"><h2>Путь клиента</h2><div class="big">{report.journey_stages}</div><div class="label">этапов CJM</div></div>
  <div class="card"><h2>SEO</h2><div class="big">{report.seo_keywords}</div><div class="label">ключевых фраз</div></div>
  <div class="card"><h2>UGC</h2><div class="big">{report.ugc_templates}</div><div class="label">шаблонов</div></div>
  <div class="card"><h2>Аудит</h2><div class="big">{report.audit_items}</div><div class="label">пунктов проверки</div></div>
</div>

<div class="grid" style="margin-bottom:24px">
  <div class="card"><h2>Вебинар-воронка</h2><div class="big">{report.webinar_messages}</div><div class="label">писем в цепочке</div></div>
  <div class="card"><h2>Антикризис</h2><div class="big">{report.crisis_items}</div><div class="label">протоколов</div></div>
  <div class="card"><h2>Геймификация</h2><div class="big">{report.gamification_elements}</div><div class="label">элементов</div></div>
  <div class="card"><h2>Удержание</h2><div class="big">{report.retention_tactics}</div><div class="label">тактик</div></div>
</div>

<div class="grid" style="margin-bottom:24px">
  <div class="card"><h2>ROI</h2><div class="big">{report.roi_streams}</div><div class="label">потоков дохода</div></div>
  <div class="card"><h2>Партнёры</h2><div class="big">{report.partnership_items}</div><div class="label">элементов программы</div></div>
  <div class="card"><h2>A/B цены</h2><div class="big">{report.price_variants}</div><div class="label">вариантов</div></div>
  <div class="card"><h2>Бенчмарки</h2><div class="big">{report.benchmark_items}</div><div class="label">метрик</div></div>
  <div class="card"><h2>Онбординг</h2><div class="big">{report.onboarding_steps}</div><div class="label">шагов</div></div>
  <div class="card"><h2>Отзывы</h2><div class="big">{report.testimonial_templates}</div><div class="label">шаблонов</div></div>
</div>

<div class="grid" style="margin-bottom:24px">
  <div class="card"><h2>Апсейл</h2><div class="big">{report.upsell_paths}</div><div class="label">путей продажи</div></div>
  <div class="card"><h2>Автоворонка</h2><div class="big">{report.funnel_auto_items}</div><div class="label">элементов</div></div>
  <div class="card"><h2>Тарифы</h2><div class="big">{report.pricing_tiers}</div><div class="label">тарифов/прогнозов</div></div>
  <div class="card"><h2>Email-аналитика</h2><div class="big">{report.email_analytics_items}</div><div class="label">правил</div></div>
  <div class="card"><h2>Медиа</h2><div class="big">{report.media_specs}</div><div class="label">спецификаций</div></div>
  <div class="card"><h2>Локализация</h2><div class="big">{report.localization_entries}</div><div class="label">записей</div></div>
</div>

<div class="grid" style="margin-bottom:24px">
  <div class="card"><h2>Партнёры (дашборд)</h2><div class="big">{report.affiliate_items}</div><div class="label">элементов</div></div>
  <div class="card"><h2>Аналитика</h2><div class="big">{report.analytics_report_items}</div><div class="label">отчётных секций</div></div>
  <div class="card"><h2>Согласование</h2><div class="big">{report.approval_stages}</div><div class="label">этапов</div></div>
  <div class="card"><h2>Уведомления</h2><div class="big">{report.notification_rules}</div><div class="label">правил</div></div>
  <div class="card"><h2>TG-бот</h2><div class="big">{report.bot_config_items}</div><div class="label">элементов</div></div>
  <div class="card"><h2>Календарь-генератор</h2><div class="big">{report.calendar_gen_items}</div><div class="label">настроек</div></div>
</div>

<div class="grid" style="margin-bottom:24px">
  <div class="card"><h2>Дашборд KPI</h2><div class="big">{report.dashboard_kpis}</div><div class="label">метрик</div></div>
  <div class="card"><h2>Реф. аналитика</h2><div class="big">{report.referral_campaigns}</div><div class="label">кампаний</div></div>
  <div class="card"><h2>Контент-микс</h2><div class="big">{report.content_mix_days}</div><div class="label">дней</div></div>
  <div class="card"><h2>Диспетчер</h2><div class="big">{report.dispatcher_items}</div><div class="label">правил</div></div>
  <div class="card"><h2>Авто-постер</h2><div class="big">{report.auto_poster_items}</div><div class="label">настроек</div></div>
</div>

<div class="files">
<h2>Созданные файлы ({len(report.files_created)})</h2>
<ul>{files_list}</ul>
</div>

</body>
</html>"""


def export_daily_report_html(
    report: DailyReport, output_path: str | None = None
) -> str:
    if output_path is None:
        out_dir = Path(report.export_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        output_path = str(out_dir / "daily_report.html")
    html = render_daily_report_html(report)
    Path(output_path).write_text(html, encoding="utf-8")
    return output_path
