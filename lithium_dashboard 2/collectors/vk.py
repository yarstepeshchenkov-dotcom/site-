"""
Сборщик из VK через ОФИЦИАЛЬНОЕ API (api.vk.com).

1. Упоминания бренда: newsfeed.search — поиск публичных постов по запросам.
2. Реклама конкурентов: wall.get по группам конкурентов — посты,
   помеченные как реклама (marked_as_ads) или содержащие промо-маркеры.

Нужен сервисный ключ VK (VK_SERVICE_TOKEN в .env):
  1. https://dev.vk.com → создать Standalone-приложение (2 минуты)
  2. В настройках приложения скопировать «Сервисный ключ доступа»
Ключ бесплатный, лимиты API хватает с запасом.
"""

import os
import time
import logging
from datetime import datetime, timezone

import httpx

from .common import (
    save_mention, save_ad, make_external_id, detect_b2b,
)

logger = logging.getLogger("collectors.vk")

VK_API = "https://api.vk.com/method"
VK_TOKEN = os.getenv("VK_SERVICE_TOKEN", "")
VK_API_VERSION = "5.199"

# Поисковые запросы для упоминаний бренда (через запятую в .env)
BRAND_QUERIES = [q.strip() for q in os.getenv(
    "VK_BRAND_QUERIES", "кухни LITHIUM, lithiumhome, литиум кухни"
).split(",") if q.strip()]

# Группы конкурентов ВК: из .env (через запятую) либо из collectors/competitors.py
# (поле vk_group у конкурентов — заполните для тех, кого хотите мониторить).
def _competitor_groups() -> list[str]:
    env_groups = [g.strip() for g in os.getenv("VK_COMPETITOR_GROUPS", "").split(",") if g.strip()]
    if env_groups:
        return env_groups
    from .competitors import vk_tracked_groups
    return vk_tracked_groups()

COMPETITOR_GROUPS = _competitor_groups()

PROMO_MARKERS = ["скидк", "акци", "рассрочк", "успей", "только до", "выгод", "%", "распродаж", "дарим", "подарок при"]


def _vk_call(method: str, **params) -> dict | None:
    if not VK_TOKEN:
        logger.warning("VK_SERVICE_TOKEN не задан — сбор из VK пропущен.")
        return None
    params.update({"access_token": VK_TOKEN, "v": VK_API_VERSION})
    try:
        resp = httpx.get(f"{VK_API}/{method}", params=params, timeout=15.0)
        data = resp.json()
        if "error" in data:
            logger.error(f"VK API {method}: {data['error'].get('error_msg')}")
            return None
        return data.get("response")
    except (httpx.RequestError, ValueError) as e:
        logger.error(f"VK API {method} request failed: {e}")
        return None


def _ts_to_iso(ts: int) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).replace(tzinfo=None).isoformat()


def collect_mentions() -> int:
    """Поиск упоминаний бренда в публичных постах VK. Возвращает число новых записей."""
    new_count = 0
    for query in BRAND_QUERIES:
        resp = _vk_call("newsfeed.search", q=query, count=100, extended=0)
        if not resp:
            continue
        for item in resp.get("items", []):
            text = (item.get("text") or "").strip()
            if len(text) < 15:  # отсекаем пустые/односложные
                continue
            owner, post_id = item.get("owner_id"), item.get("id")
            ext_id = make_external_id("vk", owner, post_id)
            url_hint = f"vk.com/wall{owner}_{post_id}"
            if save_mention(
                source=f"VK ({url_hint})",
                text=text,
                created_at=_ts_to_iso(item.get("date", 0)),
                external_id=ext_id,
                is_b2b=detect_b2b(text),
            ):
                new_count += 1
        time.sleep(0.4)  # лимит VK: 3 запроса/сек на сервисный ключ
    logger.info(f"VK mentions: +{new_count} новых")
    return new_count


def collect_competitor_ads() -> int:
    """Промо-посты из групп конкурентов ВК. Возвращает число новых записей."""
    new_count = 0
    for group in COMPETITOR_GROUPS:
        resp = _vk_call("wall.get", domain=group, count=50)
        if not resp:
            continue
        for item in resp.get("items", []):
            text = (item.get("text") or "").strip()
            is_marked_ad = bool(item.get("marked_as_ads"))
            has_promo = any(m in text.lower() for m in PROMO_MARKERS)
            if not (is_marked_ad or has_promo) or len(text) < 15:
                continue
            owner, post_id = item.get("owner_id"), item.get("id")
            ext_id = make_external_id("vk_ad", owner, post_id)
            title = text.split("\n")[0][:200]
            if save_ad(
                competitor=group,
                title=title,
                platform="VK",
                url=f"https://vk.com/wall{owner}_{post_id}",
                created_at=_ts_to_iso(item.get("date", 0)),
                external_id=ext_id,
            ):
                new_count += 1
        time.sleep(0.4)
    logger.info(f"VK competitor ads: +{new_count} новых")
    return new_count


def run() -> dict:
    return {
        "vk_mentions": collect_mentions(),
        "vk_ads": collect_competitor_ads(),
    }
