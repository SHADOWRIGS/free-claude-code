"""Centralized brand configuration — single source of truth for URLs and handles.

All product URLs, social handles, referral links, and brand constants live
here. Override defaults by placing a ``smm.toml`` file in the working
directory (or the repo root). Every other module imports from here instead
of hardcoding URLs.

TOML structure (all sections optional — omit to keep defaults)::

    brand = "ShadowRigs"
    support_email = "support@shadowrigs.com"
    telegram_contact = "https://t.me/shadowrigs"

    [courses]
    cybersecurity = "https://shadowrigs.gumroad.com/l/bugbounty-pro"
    blue_team = "https://shadowrigs.gumroad.com/l/cyber-shield-100"
    red_team = "https://shadowrigs.gumroad.com/l/bugbounty-pro"
    machine_learning = "https://shadowrigs.gumroad.com/l/classic-ml"

    [referral]
    gadgets = "https://aliexpress.com/store/shadowrigs"
    network = "https://aliexpress.com/store/shadowrigs-network"

    [social]
    telegram = "https://t.me/shadowrigs"
    youtube = ""
    tiktok = ""
    vk = ""
    instagram = ""
"""

# ruff: noqa: RUF001

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class CourseURLs:
    cybersecurity: str = "https://shadowrigs.gumroad.com/l/bugbounty-pro"
    blue_team: str = "https://shadowrigs.gumroad.com/l/cyber-shield-100"
    red_team: str = "https://shadowrigs.gumroad.com/l/bugbounty-pro"
    machine_learning: str = "https://shadowrigs.gumroad.com/l/classic-ml"
    blue_team_free: str = "https://shadowrigs.gumroad.com/l/cyber-shield-free"
    ml_free: str = "https://shadowrigs.gumroad.com/l/classic-ml-sample"

    def by_pillar_label(self) -> dict[str, str]:
        return {
            "Курс Cyber Security & Ethical Hacking": self.cybersecurity,
            "Курс Blue Team / Defensive Security": self.blue_team,
            "Курс Red Team / Offensive Security": self.red_team,
            "Курс Machine Learning & AI": self.machine_learning,
        }

    def free_samples(self) -> dict[str, str]:
        return {
            "Blue Team / Defensive Security": self.blue_team_free,
            "Machine Learning & AI": self.ml_free,
        }


@dataclass(frozen=True)
class ReferralURLs:
    gadgets: str = "https://aliexpress.com/store/shadowrigs"
    network: str = "https://aliexpress.com/store/shadowrigs-network"

    def by_pillar_label(self) -> dict[str, str]:
        return {
            "AliExpress - Гаджеты для хакеров": self.gadgets,
            "AliExpress - Сетевое оборудование": self.network,
        }


@dataclass(frozen=True)
class SocialHandles:
    telegram: str = "https://t.me/shadowrigs"
    youtube: str = ""
    tiktok: str = ""
    vk: str = ""
    instagram: str = ""


@dataclass(frozen=True)
class SiteConfig:
    brand: str = "ShadowRigs"
    support_email: str = "support@shadowrigs.com"
    telegram_contact: str = "https://t.me/shadowrigs"
    courses: CourseURLs = field(default_factory=CourseURLs)
    referral: ReferralURLs = field(default_factory=ReferralURLs)
    social: SocialHandles = field(default_factory=SocialHandles)

    def all_base_urls(self) -> dict[str, str]:
        return {**self.courses.by_pillar_label(), **self.referral.by_pillar_label()}

    def free_sample_urls(self) -> dict[str, str]:
        """Map referral_label → free sample URL for pillars that have one."""
        mapping: dict[str, str] = {}
        samples = self.courses.free_samples()
        for label in self.courses.by_pillar_label():
            for short_name, free_url in samples.items():
                if short_name in label and free_url:
                    mapping[label] = free_url
                    break
        return mapping


def _load_toml(path: Path) -> dict[str, object]:
    if not path.is_file():
        return {}
    with path.open("rb") as f:
        return tomllib.load(f)


def _build_config(raw: dict[str, object]) -> SiteConfig:
    courses_raw = raw.get("courses")
    courses = (
        CourseURLs(**{k: str(v) for k, v in courses_raw.items()})
        if isinstance(courses_raw, dict)
        else CourseURLs()
    )
    referral_raw = raw.get("referral")
    referral = (
        ReferralURLs(**{k: str(v) for k, v in referral_raw.items()})
        if isinstance(referral_raw, dict)
        else ReferralURLs()
    )
    social_raw = raw.get("social")
    social = (
        SocialHandles(**{k: str(v) for k, v in social_raw.items()})
        if isinstance(social_raw, dict)
        else SocialHandles()
    )
    return SiteConfig(
        brand=str(raw.get("brand", "ShadowRigs")),
        support_email=str(raw.get("support_email", "support@shadowrigs.com")),
        telegram_contact=str(raw.get("telegram_contact", "https://t.me/shadowrigs")),
        courses=courses,
        referral=referral,
        social=social,
    )


def load_config(config_path: Path | None = None) -> SiteConfig:
    if config_path is None:
        config_path = Path("smm.toml")
    raw = _load_toml(config_path)
    if not raw:
        return SiteConfig()
    return _build_config(raw)


_cached_config: SiteConfig | None = None


def get_config() -> SiteConfig:
    global _cached_config
    if _cached_config is None:
        _cached_config = load_config()
    return _cached_config


def reset_config() -> None:
    global _cached_config
    _cached_config = None
