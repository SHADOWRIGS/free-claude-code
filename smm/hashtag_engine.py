"""Smart hashtag engine with niche-optimized tag pools.

Generates balanced hashtag sets mixing high-frequency (reach),
medium-frequency (discoverability), and low-frequency/niche (engagement)
tags. Each pillar has its own curated pool.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

HASHTAG_POOLS: dict[str, dict[str, list[str]]] = {
    "Cyber Security & Ethical Hacking": {
        "high": [
            "#cybersecurity",
            "#hacking",
            "#infosec",
            "#security",
            "#tech",
            "#programming",
            "#coding",
            "#linux",
            "#python",
            "#developer",
        ],
        "mid": [
            "#ethicalhacking",
            "#pentesting",
            "#bugbounty",
            "#cybersec",
            "#hackerlife",
            "#ctf",
            "#kalilinux",
            "#osint",
            "#malware",
            "#vulnerability",
        ],
        "niche": [
            "#burpsuite",
            "#metasploit",
            "#nmap",
            "#wireshark",
            "#hackthebox",
            "#tryhackme",
            "#owasp",
            "#zerodayexploit",
            "#reverseengineering",
            "#forensics",
        ],
    },
    "Blue Team / Defensive Security": {
        "high": [
            "#cybersecurity",
            "#infosec",
            "#security",
            "#tech",
            "#cloud",
            "#devops",
            "#IT",
            "#networking",
            "#sysadmin",
            "#linux",
        ],
        "mid": [
            "#blueteam",
            "#soc",
            "#siem",
            "#threatdetection",
            "#incidentresponse",
            "#dfir",
            "#malwareanalysis",
            "#threatintel",
            "#zerotrust",
            "#compliance",
        ],
        "niche": [
            "#splunk",
            "#elastic",
            "#crowdstrike",
            "#sentinelone",
            "#yara",
            "#sigma",
            "#mitre",
            "#socanalyst",
            "#threatmodeling",
            "#endpointsecurity",
        ],
    },
    "Red Team / Offensive Security": {
        "high": [
            "#cybersecurity",
            "#hacking",
            "#infosec",
            "#security",
            "#linux",
            "#python",
            "#tech",
            "#programming",
            "#coding",
            "#developer",
        ],
        "mid": [
            "#redteam",
            "#pentesting",
            "#offensive",
            "#exploit",
            "#bugbounty",
            "#ctf",
            "#hackerlife",
            "#socialengineering",
            "#phishing",
            "#privilegeescalation",
        ],
        "niche": [
            "#cobalt_strike",
            "#mimikatz",
            "#bloodhound",
            "#hashcat",
            "#responder",
            "#c2framework",
            "#lateralmovement",
            "#adattack",
            "#shellcode",
            "#redteamtools",
        ],
    },
    "Machine Learning & AI": {
        "high": [
            "#ai",
            "#machinelearning",
            "#datascience",
            "#python",
            "#tech",
            "#programming",
            "#coding",
            "#deeplearning",
            "#technology",
            "#innovation",
        ],
        "mid": [
            "#neuralnetwork",
            "#nlp",
            "#computervision",
            "#tensorflow",
            "#pytorch",
            "#gpt",
            "#llm",
            "#chatgpt",
            "#generativeai",
            "#mlops",
        ],
        "niche": [
            "#rag",
            "#finetuning",
            "#huggingface",
            "#transformers",
            "#langchain",
            "#promptengineering",
            "#aiagent",
            "#embeddings",
            "#vectordb",
            "#localllm",
        ],
    },
    "AliExpress - Гаджеты": {
        "high": [
            "#gadgets",
            "#tech",
            "#aliexpress",
            "#unboxing",
            "#review",
            "#technology",
            "#techreview",
            "#cool",
            "#musthave",
            "#budget",
        ],
        "mid": [
            "#hackergadgets",
            "#techgadgets",
            "#aliexpressfinds",
            "#cheaptech",
            "#budgettech",
            "#gadgetreview",
            "#techtips",
            "#bestgadgets",
            "#cooltech",
            "#affordable",
        ],
        "niche": [
            "#flipperzero",
            "#wifiadapter",
            "#hackrf",
            "#esp32",
            "#raspberrypi",
            "#arduino",
            "#hackingtools",
            "#networkhardware",
            "#sdr",
            "#pentest_gadgets",
        ],
    },
}

RUSSIAN_HASHTAG_POOLS: dict[str, dict[str, list[str]]] = {
    "Cyber Security & Ethical Hacking": {
        "high": [
            "#кибербезопасность",
            "#хакинг",
            "#программирование",
            "#айти",
            "#технологии",
            "#разработка",
            "#инфобез",
            "#безопасность",
        ],
        "mid": [
            "#этичныйхакинг",
            "#пентест",
            "#багбаунти",
            "#взлом",
            "#хакер",
            "#информационнаябезопасность",
            "#линукс",
            "#питон",
        ],
        "niche": [
            "#каликсеро",
            "#каликсеросигнал",
            "#бурпсюит",
            "#метасплоит",
            "#кибербез",
            "#owasp10",
            "#sqlинъекция",
            "#реверсинг",
        ],
    },
    "Blue Team / Defensive Security": {
        "high": [
            "#кибербезопасность",
            "#инфобез",
            "#айти",
            "#безопасность",
            "#облако",
            "#девопс",
            "#сисадмин",
            "#сети",
        ],
        "mid": [
            "#блютим",
            "#соц",
            "#сием",
            "#мониторинг",
            "#инцидент",
            "#реагирование",
            "#защита",
            "#киберзащита",
        ],
        "niche": [
            "#сплънк",
            "#эластик",
            "#сигма",
            "#митра",
            "#ибшник",
            "#аудитбезопасности",
            "#логи",
            "#форензика",
        ],
    },
    "Red Team / Offensive Security": {
        "high": [
            "#кибербезопасность",
            "#хакинг",
            "#инфобез",
            "#безопасность",
            "#линукс",
            "#питон",
            "#технологии",
            "#программирование",
        ],
        "mid": [
            "#редтим",
            "#пентест",
            "#наступательная",
            "#эксплоит",
            "#багбаунти",
            "#соцтех",
            "#фишинг",
            "#привэск",
        ],
        "niche": [
            "#кобальт",
            "#мимикатс",
            "#хашкэт",
            "#снифер",
            "#латеральное",
            "#бэкдор",
            "#шеллкод",
            "#адатака",
        ],
    },
    "Machine Learning & AI": {
        "high": [
            "#ии",
            "#нейросеть",
            "#машинноеобучение",
            "#датасайнс",
            "#питон",
            "#технологии",
            "#программирование",
            "#искусственныйинтеллект",
        ],
        "mid": [
            "#глубокоеобучение",
            "#нлп",
            "#компьютерноезрение",
            "#чатгпт",
            "#генеративныйии",
            "#млопс",
            "#большиеданные",
            "#аналитика",
        ],
        "niche": [
            "#промптинжиниринг",
            "#файнтюнинг",
            "#рагсистема",
            "#лангчейн",
            "#ииагент",
            "#эмбеддинги",
            "#локальнаямодель",
            "#стабилдиффузия",
        ],
    },
    "AliExpress - Гаджеты": {
        "high": [
            "#гаджеты",
            "#технологии",
            "#алиэкспресс",
            "#обзор",
            "#распаковка",
            "#бюджетно",
            "#техника",
            "#покупки",
        ],
        "mid": [
            "#хакергаджеты",
            "#техгаджеты",
            "#находкиалиэкспресс",
            "#бюджетнаятехника",
            "#скидки",
            "#подборка",
            "#топгаджетов",
            "#лучшеесалиэкспресс",
        ],
        "niche": [
            "#флипперзеро",
            "#вайфаиадаптер",
            "#esp32проект",
            "#малинка",
            "#ардуино",
            "#сдрприёмник",
            "#хакерскийнабор",
            "#сетевоеоборудование",
        ],
    },
}


@dataclass(frozen=True, slots=True)
class HashtagSet:
    high: list[str]
    mid: list[str]
    niche: list[str]

    @property
    def all_tags(self) -> list[str]:
        return self.high + self.mid + self.niche

    @property
    def as_string(self) -> str:
        return " ".join(self.all_tags)

    @property
    def count(self) -> int:
        return len(self.all_tags)


def _resolve_pool(
    pillar_name: str,
    pools: dict[str, dict[str, list[str]]],
) -> dict[str, list[str]]:
    pool = pools.get(pillar_name)
    if pool is None:
        for key in pools:
            if key.lower().startswith(pillar_name.lower()[:10]):
                pool = pools[key]
                break
    if pool is None:
        first_key = next(iter(pools))
        pool = pools[first_key]
    return pool


def generate_hashtags(
    pillar_name: str,
    count: int = 15,
    high_ratio: float = 0.3,
    mid_ratio: float = 0.4,
    niche_ratio: float = 0.3,
    seed: int | None = None,
    *,
    locale: str = "mix",
) -> HashtagSet:
    if seed is not None:
        random.seed(seed)

    en_pool = _resolve_pool(pillar_name, HASHTAG_POOLS)
    ru_pool = _resolve_pool(pillar_name, RUSSIAN_HASHTAG_POOLS)

    n_high = max(1, round(count * high_ratio))
    n_niche = max(1, round(count * niche_ratio))
    n_mid = count - n_high - n_niche

    if locale == "ru":
        pool = ru_pool
    elif locale == "en":
        pool = en_pool
    else:
        pool = {
            tier: en_pool[tier] + ru_pool[tier] for tier in ("high", "mid", "niche")
        }

    high = random.sample(pool["high"], min(n_high, len(pool["high"])))
    mid = random.sample(pool["mid"], min(n_mid, len(pool["mid"])))
    niche = random.sample(pool["niche"], min(n_niche, len(pool["niche"])))

    return HashtagSet(high=high, mid=mid, niche=niche)


def hashtag_report(pillar_name: str) -> str:
    en_pool = HASHTAG_POOLS.get(pillar_name)
    ru_pool = RUSSIAN_HASHTAG_POOLS.get(pillar_name)
    if en_pool is None and ru_pool is None:
        return f"Нет пула хештегов для «{pillar_name}»"

    tier_label = {
        "high": "Высокочастотные",
        "mid": "Среднечастотные",
        "niche": "Нишевые",
    }
    lines = [f"Хештег-пул для «{pillar_name}»:\n"]

    for lang, pool, header in (
        ("EN", en_pool, "  Английские:"),
        ("RU", ru_pool, "  Русские:"),
    ):
        if pool is None:
            continue
        lines.append(header)
        for tier, tags in pool.items():
            lines.append(f"    {tier_label.get(tier, tier)} ({len(tags)}):")
            lines.append(f"      {' '.join(tags)}")
        lines.append(f"    Итого {lang}: {sum(len(t) for t in pool.values())} тегов")

    total = sum(len(t) for p in (en_pool, ru_pool) if p for t in p.values())
    lines.append(f"\n  Всего: {total} тегов (EN + RU)")
    return "\n".join(lines)
