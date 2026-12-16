"""Daily content runner — generates today's posts for all platforms.

Orchestrates the full pipeline for a single day:
1. Generate posts via content pipeline (enrich, score, CTA, testimonials)
2. Build platform-specific distribution packages
3. Export everything to ready-to-post JSON + human-readable summary
4. If TG_BOT_TOKEN is set, publish Telegram posts to the channel
5. Return a structured report for dashboards and notifications

This is the operational heart of the SMM system — run it daily
to get copy-paste-ready content for Instagram, TikTok, YouTube, VK, Telegram.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from datetime import UTC, date, datetime
from pathlib import Path

from smm.content_pipeline import EnrichedPost, PipelineResult, run_pipeline
from smm.distributor import WeeklyDistribution, build_distribution
from smm.post_generator import ALL_PLATFORMS


@dataclass(frozen=True, slots=True)
class PlatformDelivery:
    platform: str
    post_count: int
    top_topic: str
    avg_score: float
    time_slots: list[str]


@dataclass(slots=True)
class DailyReport:
    run_date: date
    run_ts: str
    total_posts: int
    platforms: list[PlatformDelivery]
    avg_score: float
    top_post_topic: str
    top_post_platform: str
    top_post_score: int
    by_pillar: dict[str, int]
    by_stage: dict[str, int]
    export_dir: str
    files_created: list[str]
    tg_published: int = 0
    tg_failed: int = 0
    tg_errors: list[str] = field(default_factory=list)
    vk_published: int = 0
    vk_failed: int = 0
    vk_errors: list[str] = field(default_factory=list)
    schedule_suggestions: int = 0
    repurposed_count: int = 0
    checklist_ready: int = 0
    checklist_total: int = 0
    compliance_rules: int = 0
    funnel_stages: int = 0
    ab_topic_pairs: int = 0
    journey_stages: int = 0
    seo_keywords: int = 0
    ugc_templates: int = 0
    audit_items: int = 0
    webinar_messages: int = 0
    crisis_items: int = 0
    gamification_elements: int = 0
    retention_tactics: int = 0
    listening_tracks: int = 0
    roi_streams: int = 0
    partnership_items: int = 0
    price_variants: int = 0
    benchmark_items: int = 0
    onboarding_steps: int = 0
    testimonial_templates: int = 0
    upsell_paths: int = 0
    funnel_auto_items: int = 0
    pricing_tiers: int = 0
    email_analytics_items: int = 0
    media_specs: int = 0
    localization_entries: int = 0
    affiliate_items: int = 0
    analytics_report_items: int = 0
    approval_stages: int = 0
    notification_rules: int = 0
    bot_config_items: int = 0
    calendar_gen_items: int = 0
    dashboard_kpis: int = 0
    referral_campaigns: int = 0
    content_mix_days: int = 0
    dispatcher_items: int = 0
    auto_poster_items: int = 0

    def summary_text(self) -> str:
        lines = [
            f"{'=' * 55}",
            f"  ЕЖЕДНЕВНЫЙ КОНТЕНТ-ПАКЕТ — {self.run_date.isoformat()}",
            f"{'=' * 55}",
            f"  Запуск: {self.run_ts}",
            f"  Всего постов: {self.total_posts}",
            f"  Средний скоринг: {self.avg_score:.1f}/100",
            "",
            "  ПЛАТФОРМЫ:",
        ]
        for pd in self.platforms:
            lines.append(
                f"    {pd.platform:12s} — {pd.post_count} постов, "
                f"скоринг {pd.avg_score:.0f}, "
                f"слоты: {', '.join(pd.time_slots)}"
            )
            lines.append(f"{'':16s}топ: {pd.top_topic}")

        lines.append("\n  ЛУЧШИЙ ПОСТ:")
        lines.append(
            f"    [{self.top_post_score}/100] {self.top_post_platform} — "
            f"{self.top_post_topic}"
        )
        lines.append("\n  НАПРАВЛЕНИЯ:")
        for pil, cnt in sorted(self.by_pillar.items()):
            lines.append(f"    {pil}: {cnt}")
        lines.append("\n  ВОРОНКА:")
        for stg, cnt in sorted(self.by_stage.items()):
            lines.append(f"    {stg.upper()}: {cnt}")
        lines.append("\n  ИНСТРУМЕНТЫ:")
        lines.append(
            f"    Оптимизация расписания: {self.schedule_suggestions} рекомендаций"
        )
        lines.append(f"    Репёрпоз контента: {self.repurposed_count} адаптаций")
        lines.append(
            f"    Чеклист запуска: {self.checklist_ready}/{self.checklist_total} готово"
        )
        if self.compliance_rules:
            lines.append(f"    Комплаенс-правила: {self.compliance_rules}")
        if self.funnel_stages:
            lines.append(f"    Воронки конверсии: {self.funnel_stages} этапов")
        if self.ab_topic_pairs:
            lines.append(f"    A/B тест тем: {self.ab_topic_pairs} пар")
        if self.journey_stages:
            lines.append(f"    Путь клиента: {self.journey_stages} этапов")
        if self.seo_keywords:
            lines.append(f"    SEO-пакет: {self.seo_keywords} ключевых фраз")
        if self.ugc_templates:
            lines.append(f"    UGC-шаблоны: {self.ugc_templates}")
        if self.audit_items:
            lines.append(f"    Аудит контента: {self.audit_items} пунктов")
        if self.webinar_messages:
            lines.append(f"    Вебинар-воронка: {self.webinar_messages} писем")
        if self.crisis_items:
            lines.append(f"    Антикризис: {self.crisis_items} протоколов")
        if self.gamification_elements:
            lines.append(f"    Геймификация: {self.gamification_elements} элементов")
        if self.retention_tactics:
            lines.append(f"    Удержание: {self.retention_tactics} тактик")
        if self.listening_tracks:
            lines.append(f"    Мониторинг: {self.listening_tracks} трекеров")
        if self.roi_streams:
            lines.append(f"    ROI-трекер: {self.roi_streams} потоков")
        if self.partnership_items:
            lines.append(f"    Партнёрская программа: {self.partnership_items}")
        if self.price_variants:
            lines.append(f"    A/B цены: {self.price_variants} вариантов")
        if self.benchmark_items:
            lines.append(f"    Бенчмарки: {self.benchmark_items}")
        if self.onboarding_steps:
            lines.append(f"    Онбординг: {self.onboarding_steps} шагов")
        if self.testimonial_templates:
            lines.append(f"    Отзывы: {self.testimonial_templates} шаблонов")
        if self.upsell_paths:
            lines.append(f"    Апсейл: {self.upsell_paths} путей")
        if self.funnel_auto_items:
            lines.append(f"    Автоворонка: {self.funnel_auto_items} элементов")
        if self.pricing_tiers:
            lines.append(f"    Калькулятор цен: {self.pricing_tiers} тарифов")
        if self.email_analytics_items:
            lines.append(f"    Email-аналитика: {self.email_analytics_items}")
        if self.media_specs:
            lines.append(f"    Медиа-библиотека: {self.media_specs} спецификаций")
        if self.localization_entries:
            lines.append(f"    Локализация: {self.localization_entries} записей")
        if self.affiliate_items:
            lines.append(f"    Партнёрский дашборд: {self.affiliate_items}")
        if self.analytics_report_items:
            lines.append(f"    Аналитические отчёты: {self.analytics_report_items}")
        if self.approval_stages:
            lines.append(f"    Согласование контента: {self.approval_stages} этапов")
        if self.notification_rules:
            lines.append(f"    Уведомления: {self.notification_rules} правил")
        if self.bot_config_items:
            lines.append(f"    Telegram-бот: {self.bot_config_items} элементов")
        if self.calendar_gen_items:
            lines.append(f"    Генератор календаря: {self.calendar_gen_items}")
        if self.dashboard_kpis:
            lines.append(f"    Аналитика-дашборд: {self.dashboard_kpis} KPI")
        if self.referral_campaigns:
            lines.append(
                f"    Реферальная аналитика: {self.referral_campaigns} кампаний"
            )
        if self.content_mix_days:
            lines.append(f"    Микс контента: {self.content_mix_days} дней")
        if self.dispatcher_items:
            lines.append(f"    Диспетчер уведомлений: {self.dispatcher_items}")
        if self.auto_poster_items:
            lines.append(f"    Авто-постер: {self.auto_poster_items} настроек")

        if self.tg_published or self.tg_failed:
            lines.append("\n  TELEGRAM:")
            lines.append(f"    Отправлено: {self.tg_published}")
            if self.tg_failed:
                lines.append(f"    Ошибок: {self.tg_failed}")
                lines.extend(f"      - {err}" for err in self.tg_errors)
        if self.vk_published or self.vk_failed:
            lines.append("\n  VK:")
            lines.append(f"    Опубликовано: {self.vk_published}")
            if self.vk_failed:
                lines.append(f"    Ошибок: {self.vk_failed}")
                lines.extend(f"      - {err}" for err in self.vk_errors)

        lines.append(f"\n  ФАЙЛЫ ({len(self.files_created)}):")
        lines.append(f"    Директория: {self.export_dir}")
        lines.extend(f"    {Path(f).name}" for f in self.files_created)
        lines.append("=" * 55)
        return "\n".join(lines)


def _platform_delivery(enriched: list[EnrichedPost], platform: str) -> PlatformDelivery:
    posts = [e for e in enriched if e.post.platform == platform]
    if not posts:
        return PlatformDelivery(
            platform=platform,
            post_count=0,
            top_topic="",
            avg_score=0.0,
            time_slots=[],
        )
    avg = sum(e.score for e in posts) / len(posts)
    top = max(posts, key=lambda e: e.score)
    slots = sorted({e.post.time_slot for e in posts})
    return PlatformDelivery(
        platform=platform,
        post_count=len(posts),
        top_topic=top.post.topic,
        avg_score=avg,
        time_slots=slots,
    )


def run_daily(
    seed: int | None = None,
    out_dir: Path | None = None,
    *,
    publish: bool = False,
) -> DailyReport:
    today = date.today()
    now_ts = datetime.now(tz=UTC).strftime("%Y-%m-%d %H:%M UTC")

    if out_dir is None:
        out_dir = Path("smm_data") / "daily" / today.isoformat()

    effective_seed = seed if seed is not None else int(today.toordinal())

    pipeline: PipelineResult = run_pipeline(
        days=1, seed=effective_seed, start=today, platforms=ALL_PLATFORMS
    )

    dist: WeeklyDistribution = build_distribution(
        days=1, seed=effective_seed, platforms=ALL_PLATFORMS
    )

    out_dir.mkdir(parents=True, exist_ok=True)
    files_created: list[str] = []

    dist_paths = dist.export_all(out_dir / "packages")
    files_created.extend(str(path) for path in dist_paths.values())

    pipeline_data = {
        "run_date": today.isoformat(),
        "total": pipeline.total,
        "avg_score": round(pipeline.avg_score, 1),
        "by_platform": pipeline.by_platform,
        "by_pillar": pipeline.by_pillar,
        "by_stage": pipeline.by_stage,
        "posts": [
            {
                "day": e.post.day.isoformat(),
                "platform": e.post.platform,
                "pillar": e.post.pillar,
                "topic": e.post.topic,
                "time_slot": e.post.time_slot,
                "score": e.score,
                "funnel_stage": e.funnel_stage,
                "cta": e.cta_short,
                "caption": e.post.caption,
                "hashtags": e.post.hashtags,
            }
            for e in pipeline.posts
        ],
    }
    pipeline_path = out_dir / "pipeline.json"
    pipeline_path.write_text(json.dumps(pipeline_data, ensure_ascii=False, indent=2))
    files_created.append(str(pipeline_path))

    platform_names = [p.value for p in ALL_PLATFORMS]
    deliveries = [_platform_delivery(pipeline.posts, pname) for pname in platform_names]

    top = pipeline.top_posts[0] if pipeline.top_posts else None

    report = DailyReport(
        run_date=today,
        run_ts=now_ts,
        total_posts=pipeline.total,
        platforms=deliveries,
        avg_score=pipeline.avg_score,
        top_post_topic=top.post.topic if top else "",
        top_post_platform=top.post.platform if top else "",
        top_post_score=top.score if top else 0,
        by_pillar=pipeline.by_pillar,
        by_stage=pipeline.by_stage,
        export_dir=str(out_dir),
        files_created=files_created,
    )

    tg_token = os.environ.get("TG_BOT_TOKEN", "")
    tg_channel = os.environ.get("TG_CHANNEL_ID", "")
    if publish and tg_token and tg_channel:
        from smm.platforms import Platform
        from smm.ready_posts import generate_ready_posts
        from smm.telegram_publisher import (
            export_publish_log,
            publish_batch,
        )

        tg_posts = generate_ready_posts(
            days=1,
            seed=effective_seed,
            start=today,
            platforms=[Platform.TELEGRAM],
        )
        results = publish_batch(tg_posts)
        report.tg_published = sum(1 for r in results if r.success)
        report.tg_failed = sum(1 for r in results if not r.success)
        report.tg_errors = [
            f"{r.post.topic}: {r.error}" for r in results if not r.success
        ]
        log_path = out_dir / "telegram_publish_log.json"
        export_publish_log(results, log_path)
        report.files_created.append(str(log_path))

    vk_token = os.environ.get("VK_ACCESS_TOKEN", "")
    vk_owner_id = os.environ.get("VK_OWNER_ID", "")
    if publish and vk_token and vk_owner_id:
        from smm.platforms import Platform as _Platform
        from smm.ready_posts import (
            generate_ready_posts as _gen_ready,
        )
        from smm.vk_publisher import (
            export_publish_log as vk_export_log,
        )
        from smm.vk_publisher import (
            publish_batch as vk_publish_batch,
        )

        vk_posts = _gen_ready(
            days=1,
            seed=effective_seed,
            start=today,
            platforms=[_Platform.VK],
        )
        vk_results = vk_publish_batch(vk_posts)
        report.vk_published = sum(1 for r in vk_results if r.success)
        report.vk_failed = sum(1 for r in vk_results if not r.success)
        report.vk_errors = [
            f"{r.post.topic}: {r.error}" for r in vk_results if not r.success
        ]
        vk_log_path = out_dir / "vk_publish_log.json"
        vk_export_log(vk_results, vk_log_path)
        report.files_created.append(str(vk_log_path))

    from smm.content_series import export_series_json, generate_all_series
    from smm.cross_promo import export_promos_json, generate_cross_promos

    promos = generate_cross_promos(seed=effective_seed)
    promo_path = export_promos_json(promos, out_dir / "cross_promo.json")
    report.files_created.append(str(promo_path))

    all_series = generate_all_series(seed=effective_seed)
    series_path = export_series_json(all_series, out_dir / "content_series.json")
    report.files_created.append(str(series_path))

    from smm.ab_variants import export_ab_json, generate_ab_posts
    from smm.caption_validator import validate_posts
    from smm.email_sequences import export_emails_json, generate_all_emails
    from smm.posting_guide import export_posting_guide
    from smm.ready_posts import generate_ready_posts as _gen_all_ready
    from smm.utm_builder import export_utm_json, generate_utm_builder

    all_ready = _gen_all_ready(
        days=1, seed=effective_seed, start=today, platforms=ALL_PLATFORMS
    )
    guide_path = export_posting_guide(
        all_ready,
        str(out_dir / "posting_guide.md"),
        tg_auto=bool(publish and tg_token and tg_channel),
        vk_auto=bool(publish and vk_token and vk_owner_id),
    )
    report.files_created.append(guide_path)

    validation = validate_posts(all_ready)
    val_data = {
        "total": validation.total,
        "passed": validation.passed,
        "failed": validation.failed,
        "ok": validation.ok,
        "errors": [
            {"index": e.post_index, "field": e.field, "message": e.message}
            for e in validation.errors
        ],
        "warnings": [
            {"index": w.post_index, "field": w.field, "message": w.message}
            for w in validation.warnings
        ],
    }
    val_path = out_dir / "validation_report.json"
    val_path.write_text(json.dumps(val_data, ensure_ascii=False, indent=2))
    report.files_created.append(str(val_path))

    ab_posts = generate_ab_posts(
        days=1, seed=effective_seed, start=today, platforms=ALL_PLATFORMS
    )
    ab_path = export_ab_json(ab_posts, out_dir / "ab_variants.json")
    report.files_created.append(str(ab_path))

    all_emails = generate_all_emails()
    emails_path = export_emails_json(all_emails, out_dir / "email_sequences.json")
    report.files_created.append(str(emails_path))

    utm = generate_utm_builder()
    utm_path = export_utm_json(utm, out_dir / "utm_links.json")
    report.files_created.append(str(utm_path))

    from smm.ad_creative import export_ad_json, generate_ad_creatives
    from smm.audience_personas import export_personas_json, generate_personas
    from smm.biolink import generate_biolink_file
    from smm.carousel_generator import export_carousels_json, generate_carousels
    from smm.content_calendar_html import generate_calendar_file
    from smm.content_recycler import export_recycler_json, generate_content_recycler
    from smm.content_repurposer import export_repurposed_json, repurpose_batch
    from smm.content_strategy import export_strategy_json, generate_strategy
    from smm.cta_library import export_ctas_json, generate_ctas
    from smm.launch_checklist import export_checklist_json, generate_launch_checklist
    from smm.lead_magnet import export_lead_magnets_json, generate_lead_magnets
    from smm.posting_schedule_optimizer import optimize_existing_posts
    from smm.scheduler_export import export_all_formats
    from smm.seasonal_calendar import export_seasonal_json, generate_seasonal_calendar
    from smm.social_proof import export_social_proof_json, generate_social_proof_pack
    from smm.story_generator import export_story_packs_json, generate_story_packs
    from smm.viral_hooks import export_hooks_json, pick_random_hooks

    cal_path = generate_calendar_file(all_ready, out_dir / "content_calendar.html")
    report.files_created.append(str(cal_path))

    bio_path = generate_biolink_file(output=out_dir / "biolink.html")
    report.files_created.append(str(bio_path))

    schedule_suggestions = optimize_existing_posts(all_ready)
    report.schedule_suggestions = len(schedule_suggestions)
    sched_data = {
        "total_posts": len(all_ready),
        "suggestions": len(schedule_suggestions),
        "items": schedule_suggestions,
    }
    sched_path = out_dir / "schedule_optimization.json"
    sched_path.write_text(json.dumps(sched_data, ensure_ascii=False, indent=2))
    report.files_created.append(str(sched_path))

    recycler = generate_content_recycler()
    recycler_path = export_recycler_json(recycler, out_dir / "content_recycler.json")
    report.files_created.append(str(recycler_path))

    repurposed = repurpose_batch(all_ready)
    report.repurposed_count = len(repurposed)
    repurpose_path = export_repurposed_json(
        repurposed, out_dir / "repurposed_content.json"
    )
    report.files_created.append(str(repurpose_path))

    checklist = generate_launch_checklist()
    report.checklist_ready = checklist.ready
    report.checklist_total = checklist.total
    checklist_path = export_checklist_json(checklist, out_dir / "launch_checklist.json")
    report.files_created.append(str(checklist_path))

    daily_hooks = pick_random_hooks(count=15, seed=effective_seed)
    hooks_path = export_hooks_json(daily_hooks, out_dir / "viral_hooks.json")
    report.files_created.append(str(hooks_path))

    proof_pack = generate_social_proof_pack()
    proof_path = export_social_proof_json(proof_pack, out_dir / "social_proof.json")
    report.files_created.append(str(proof_path))

    personas = generate_personas()
    personas_path = export_personas_json(personas, out_dir / "audience_personas.json")
    report.files_created.append(str(personas_path))

    seasonal = generate_seasonal_calendar()
    seasonal_path = export_seasonal_json(seasonal, out_dir / "seasonal_calendar.json")
    report.files_created.append(str(seasonal_path))

    ad_pack = generate_ad_creatives()
    ad_path = export_ad_json(ad_pack, out_dir / "ad_creatives.json")
    report.files_created.append(str(ad_path))

    story_packs = generate_story_packs(count=5, seed=effective_seed)
    stories_path = export_story_packs_json(story_packs, out_dir / "story_packs.json")
    report.files_created.append(str(stories_path))

    carousel_packs = generate_carousels(count=5, seed=effective_seed)
    carousels_path = export_carousels_json(carousel_packs, out_dir / "carousels.json")
    report.files_created.append(str(carousels_path))

    all_ctas = generate_ctas()
    ctas_path = export_ctas_json(all_ctas, out_dir / "cta_library.json")
    report.files_created.append(str(ctas_path))

    lead_magnets = generate_lead_magnets()
    lm_path = export_lead_magnets_json(lead_magnets, out_dir / "lead_magnets.json")
    report.files_created.append(str(lm_path))

    strategy = generate_strategy()
    strategy_path = export_strategy_json(strategy, out_dir / "content_strategy.json")
    report.files_created.append(str(strategy_path))

    scheduler_paths = export_all_formats(all_ready, out_dir / "scheduler_exports")
    for export_path in scheduler_paths.values():
        report.files_created.append(str(export_path))

    from smm.compliance_checker import (
        export_compliance_json,
        generate_compliance_checker,
    )
    from smm.conversion_funnel import export_funnel_json, generate_all_funnels
    from smm.topic_ab_test import export_ab_topics_json, generate_ab_topics

    all_funnels = generate_all_funnels()
    report.funnel_stages = sum(f.total_posts for f in all_funnels)
    funnel_path = export_funnel_json(all_funnels, out_dir / "conversion_funnels.json")
    report.files_created.append(str(funnel_path))

    compliance = generate_compliance_checker()
    report.compliance_rules = (
        len(compliance.platform_policies)
        + len(compliance.prohibited)
        + len(compliance.disclosures)
        + len(compliance.copyright_rules)
        + len(compliance.age_restrictions)
    )
    compliance_path = export_compliance_json(
        compliance, out_dir / "compliance_rules.json"
    )
    report.files_created.append(str(compliance_path))

    ab_topics = generate_ab_topics(seed=effective_seed)
    report.ab_topic_pairs = len(ab_topics)
    ab_topics_path = export_ab_topics_json(ab_topics, out_dir / "topic_ab_tests.json")
    report.files_created.append(str(ab_topics_path))

    from smm.brand_kit import export_brand_kit_json, generate_brand_kit
    from smm.community_manager import export_community_json, generate_community_config
    from smm.influencer_outreach import (
        export_outreach_json,
        generate_influencer_outreach,
    )
    from smm.retargeting_guide import (
        export_retargeting_json,
        generate_audiences,
        generate_retargeting_guides,
    )

    brand = generate_brand_kit()
    brand_path = export_brand_kit_json(brand, out_dir / "brand_kit.json")
    report.files_created.append(str(brand_path))

    community = generate_community_config()
    community_path = export_community_json(community, out_dir / "community_config.json")
    report.files_created.append(str(community_path))

    outreach = generate_influencer_outreach()
    outreach_path = export_outreach_json(outreach, out_dir / "influencer_outreach.json")
    report.files_created.append(str(outreach_path))

    rt_guides = generate_retargeting_guides()
    rt_audiences = generate_audiences()
    rt_path = export_retargeting_json(
        rt_guides, rt_audiences, out_dir / "retargeting_guide.json"
    )
    report.files_created.append(str(rt_path))

    from smm.setup_status import check_setup, export_setup_json

    setup = check_setup()
    setup_path = export_setup_json(setup, out_dir / "setup_status.json")
    report.files_created.append(str(setup_path))

    from smm.content_audit import export_audit_json, generate_content_audit
    from smm.customer_journey import export_journey_json, generate_customer_journey
    from smm.seo_optimizer import export_seo_json, generate_seo_pack
    from smm.ugc_templates import export_ugc_json, generate_all_ugc_templates

    cj = generate_customer_journey()
    report.journey_stages = len(cj.stages)
    cj_path = export_journey_json(cj, out_dir / "customer_journey.json")
    report.files_created.append(str(cj_path))

    seo = generate_seo_pack()
    report.seo_keywords = len(seo.keyword_clusters) + len(seo.meta_descriptions)
    seo_path = export_seo_json(seo, out_dir / "seo_pack.json")
    report.files_created.append(str(seo_path))

    ugc = generate_all_ugc_templates()
    report.ugc_templates = len(ugc)
    ugc_path = export_ugc_json(ugc, out_dir / "ugc_templates.json")
    report.files_created.append(str(ugc_path))

    audit = generate_content_audit()
    report.audit_items = len(audit.checklist) + len(audit.recommendations)
    audit_path = export_audit_json(audit, out_dir / "content_audit.json")
    report.files_created.append(str(audit_path))

    from smm.crisis_management import export_crisis_json, generate_crisis_management
    from smm.gamification import export_gamification_json, generate_gamification
    from smm.retention_strategy import (
        export_retention_json,
        generate_retention_strategy,
    )
    from smm.webinar_funnel import export_webinar_json, generate_webinar_funnel

    webinar = generate_webinar_funnel()
    report.webinar_messages = len(webinar)
    webinar_path = export_webinar_json(webinar, out_dir / "webinar_funnel.json")
    report.files_created.append(str(webinar_path))

    crisis = generate_crisis_management()
    report.crisis_items = (
        len(crisis.crisis_types)
        + len(crisis.response_templates)
        + len(crisis.protocols)
        + len(crisis.recovery_actions)
    )
    crisis_path = export_crisis_json(crisis, out_dir / "crisis_management.json")
    report.files_created.append(str(crisis_path))

    gamification = generate_gamification()
    report.gamification_elements = (
        len(gamification.badges)
        + len(gamification.challenges)
        + len(gamification.rewards)
    )
    gamification_path = export_gamification_json(
        gamification, out_dir / "gamification.json"
    )
    report.files_created.append(str(gamification_path))

    retention = generate_retention_strategy()
    report.retention_tactics = (
        len(retention.churn_signals)
        + len(retention.tactics)
        + len(retention.winback_campaigns)
    )
    retention_path = export_retention_json(
        retention, out_dir / "retention_strategy.json"
    )
    report.files_created.append(str(retention_path))

    from smm.social_listening import export_listening_json, generate_social_listening

    listening = generate_social_listening()
    report.listening_tracks = (
        len(listening.keyword_tracks)
        + len(listening.alert_triggers)
        + len(listening.competitor_tracks)
    )
    listening_path = export_listening_json(listening, out_dir / "social_listening.json")
    report.files_created.append(str(listening_path))

    from smm.ab_price_test import export_ab_price_json, generate_ab_price_test
    from smm.onboarding_flow import export_onboarding_json, generate_onboarding_flow
    from smm.partnership_program import (
        export_partnership_json,
        generate_partnership_program,
    )
    from smm.performance_benchmark import (
        export_benchmark_json,
        generate_performance_benchmark,
    )
    from smm.roi_tracker import export_roi_json, generate_roi_tracker
    from smm.testimonial_collector import (
        export_testimonial_json,
        generate_testimonial_collector,
    )

    roi = generate_roi_tracker()
    report.roi_streams = (
        len(roi.revenue_streams) + len(roi.channel_roi) + len(roi.projections)
    )
    roi_path = export_roi_json(roi, out_dir / "roi_tracker.json")
    report.files_created.append(str(roi_path))

    partnership = generate_partnership_program()
    report.partnership_items = (
        len(partnership.commission_tiers)
        + len(partnership.partner_types)
        + len(partnership.promo_materials)
    )
    partnership_path = export_partnership_json(
        partnership, out_dir / "partnership_program.json"
    )
    report.files_created.append(str(partnership_path))

    ab_price = generate_ab_price_test()
    report.price_variants = (
        len(ab_price.price_variants)
        + len(ab_price.bundles)
        + len(ab_price.discount_strategies)
    )
    ab_price_path = export_ab_price_json(ab_price, out_dir / "ab_price_test.json")
    report.files_created.append(str(ab_price_path))

    benchmark = generate_performance_benchmark()
    report.benchmark_items = (
        len(benchmark.platform_benchmarks)
        + len(benchmark.niche_benchmarks)
        + len(benchmark.growth_milestones)
    )
    benchmark_path = export_benchmark_json(
        benchmark, out_dir / "performance_benchmark.json"
    )
    report.files_created.append(str(benchmark_path))

    onboarding = generate_onboarding_flow()
    report.onboarding_steps = (
        len(onboarding.welcome_messages)
        + len(onboarding.milestones)
        + len(onboarding.faq)
    )
    onboarding_path = export_onboarding_json(
        onboarding, out_dir / "onboarding_flow.json"
    )
    report.files_created.append(str(onboarding_path))

    testimonials = generate_testimonial_collector()
    report.testimonial_templates = (
        len(testimonials.request_templates)
        + len(testimonials.categories)
        + len(testimonials.incentive_programs)
    )
    testimonial_path = export_testimonial_json(
        testimonials, out_dir / "testimonial_collector.json"
    )
    report.files_created.append(str(testimonial_path))

    from smm.email_analytics import (
        export_email_analytics_json,
        generate_email_analytics,
    )
    from smm.funnel_automation import export_funnel_json as export_fa_json
    from smm.funnel_automation import generate_funnel_automation
    from smm.localization import export_localization_json, generate_localization
    from smm.media_library import export_media_json, generate_media_library
    from smm.pricing_calculator import (
        export_pricing_json,
        generate_roi_projections,
        generate_tier_breakdowns,
    )
    from smm.upsell_engine import export_upsell_json, generate_upsell_engine

    upsell = generate_upsell_engine()
    report.upsell_paths = (
        len(upsell.upgrade_paths)
        + len(upsell.bundle_offers)
        + len(upsell.message_templates)
    )
    upsell_path = export_upsell_json(upsell, out_dir / "upsell_engine.json")
    report.files_created.append(str(upsell_path))

    fa = generate_funnel_automation()
    report.funnel_auto_items = len(fa.stages) + len(fa.messages) + len(fa.reengagement)
    fa_path = export_fa_json(fa, out_dir / "funnel_automation.json")
    report.files_created.append(str(fa_path))

    pricing_tiers = generate_tier_breakdowns()
    pricing_roi = generate_roi_projections()
    report.pricing_tiers = len(pricing_tiers) + len(pricing_roi)
    pricing_path = export_pricing_json(
        pricing_tiers, pricing_roi, out_dir / "pricing_calculator.json"
    )
    report.files_created.append(str(pricing_path))

    email_an = generate_email_analytics()
    report.email_analytics_items = (
        len(email_an.campaign_types)
        + len(email_an.segments)
        + len(email_an.auto_triggers)
    )
    email_an_path = export_email_analytics_json(
        email_an, out_dir / "email_analytics.json"
    )
    report.files_created.append(str(email_an_path))

    media = generate_media_library()
    report.media_specs = (
        len(media.image_specs) + len(media.video_specs) + len(media.canvas_templates)
    )
    media_path = export_media_json(media, out_dir / "media_library.json")
    report.files_created.append(str(media_path))

    l10n = generate_localization()
    report.localization_entries = (
        len(l10n.glossary) + len(l10n.templates) + len(l10n.cta_translations)
    )
    l10n_path = export_localization_json(l10n, out_dir / "localization.json")
    report.files_created.append(str(l10n_path))

    from smm.affiliate_dashboard import (
        export_affiliate_json,
        generate_affiliate_dashboard,
    )
    from smm.analytics_report_gen import (
        export_report_gen_json,
        generate_analytics_report_gen,
    )
    from smm.content_approval import export_approval_json, generate_approval_workflow
    from smm.content_calendar_gen import (
        export_calendar_gen_json,
        generate_content_calendar_gen,
    )
    from smm.notification_system import (
        export_notifications_json,
        generate_notification_system,
    )
    from smm.telegram_bot_config import export_bot_config_json, generate_bot_config

    ad = generate_affiliate_dashboard()
    report.affiliate_items = len(ad.tiers) + len(ad.kpis) + len(ad.promo_materials)
    ad_path = export_affiliate_json(ad, out_dir / "affiliate_dashboard.json")
    report.files_created.append(str(ad_path))

    ar = generate_analytics_report_gen()
    report.analytics_report_items = (
        len(ar.sections) + len(ar.metric_definitions) + len(ar.chart_specs)
    )
    ar_path = export_report_gen_json(ar, out_dir / "analytics_report_gen.json")
    report.files_created.append(str(ar_path))

    wf = generate_approval_workflow()
    report.approval_stages = len(wf.stages) + len(wf.roles) + len(wf.checklists)
    wf_path = export_approval_json(wf, out_dir / "content_approval.json")
    report.files_created.append(str(wf_path))

    ns = generate_notification_system()
    report.notification_rules = (
        len(ns.alert_rules) + len(ns.channels) + len(ns.milestones)
    )
    ns_path = export_notifications_json(ns, out_dir / "notification_system.json")
    report.files_created.append(str(ns_path))

    bc = generate_bot_config()
    report.bot_config_items = len(bc.commands) + len(bc.faq_items)
    bc_path = export_bot_config_json(bc, out_dir / "telegram_bot_config.json")
    report.files_created.append(str(bc_path))

    cg = generate_content_calendar_gen()
    report.calendar_gen_items = (
        len(cg.daily_slots) + len(cg.rotation_rules) + len(cg.pillar_weights)
    )
    cg_path = export_calendar_gen_json(cg, out_dir / "content_calendar_gen.json")
    report.files_created.append(str(cg_path))

    from smm.analytics_dashboard import (
        export_analytics_dashboard_json,
        generate_analytics_dashboard,
    )
    from smm.auto_poster import export_auto_poster_json, generate_auto_poster_config
    from smm.content_mixer import export_mix_json, mix_posts
    from smm.notification_dispatcher import (
        export_dispatcher_json,
        generate_notification_dispatcher,
    )
    from smm.referral_analytics import (
        export_analytics_json as export_ref_analytics_json,
    )
    from smm.referral_analytics import (
        generate_campaign_metrics,
    )

    dash = generate_analytics_dashboard(seed=effective_seed)
    report.dashboard_kpis = len(dash.kpis) + len(dash.pillar_roi) + len(dash.growth)
    dash_path = export_analytics_dashboard_json(
        dash, out_dir / "analytics_dashboard.json"
    )
    report.files_created.append(str(dash_path))

    ref_metrics = generate_campaign_metrics(seed=effective_seed)
    report.referral_campaigns = len(ref_metrics)
    ref_path = export_ref_analytics_json(
        ref_metrics, out_dir / "referral_analytics.json"
    )
    report.files_created.append(str(ref_path))

    day_mixes = mix_posts(all_ready, seed=effective_seed)
    report.content_mix_days = len(day_mixes)
    mix_path = export_mix_json(day_mixes, out_dir / "content_mix.json")
    report.files_created.append(str(mix_path))

    nd = generate_notification_dispatcher()
    report.dispatcher_items = (
        len(nd.channel_configs) + len(nd.routing_rules) + len(nd.templates)
    )
    nd_path = export_dispatcher_json(nd, out_dir / "notification_dispatcher.json")
    report.files_created.append(str(nd_path))

    ap = generate_auto_poster_config()
    report.auto_poster_items = len(ap.profiles) + len(ap.slots)
    ap_path = export_auto_poster_json(ap, out_dir / "auto_poster.json")
    report.files_created.append(str(ap_path))

    from smm.daily_report_html import export_daily_report_html

    html_path = export_daily_report_html(report, str(out_dir / "daily_report.html"))
    report.files_created.append(html_path)

    summary_path = out_dir / "daily_summary.txt"
    summary_path.write_text(report.summary_text(), encoding="utf-8")
    report.files_created.append(str(summary_path))

    report_json_path = out_dir / "daily_report.json"
    report_dict = asdict(report)
    report_dict["run_date"] = report.run_date.isoformat()
    report_json_path.write_text(json.dumps(report_dict, ensure_ascii=False, indent=2))
    report.files_created.append(str(report_json_path))

    return report
