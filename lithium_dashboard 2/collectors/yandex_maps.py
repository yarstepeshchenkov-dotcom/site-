"""
Сборщик отзывов с Яндекс.Карт.

Официального бесплатного API для чтения отзывов у Яндекса нет, поэтому
используется разбор публичной страницы организации:
    https://yandex.ru/maps/org/<любое>/<ORG_ID>/reviews/

Внутри страницы Яндекс кладёт данные в JSON (window.__PRELOADED_STATE / ld+json).
Мы парсим оба варианта. ВАЖНО: это неофициальный способ — Яндекс периодически
меняет вёрстку и может показывать капчу при частых запросах. Поэтому:
  - запрашиваем не чаще 1 раза за цикл сбора;
  - используем «браузерный» User-Agent;
  - при любой ошибке просто пишем в лог и не роняем остальные сборщики.

В .env укажите:
  YANDEX_ORG_ID=<числовой ID организации>   (виден в URL карточки на Картах)
  YANDEX_ORG_NAME=LITHIUM                   (подпись источника)
Можно несколько организаций через запятую: YANDEX_ORG_ID=123,456
"""

import os
import re
import json
import logging
from datetime import datetime, timezone

import httpx

from .common import save_mention, make_external_id, detect_b2b

logger = logging.getLogger("collectors.yandex_maps")

ORG_IDS = [o.strip() for o in os.getenv("YANDEX_ORG_ID", "").split(",") if o.strip()]
ORG_NAME = os.getenv("YANDEX_ORG_NAME", "LITHIUM")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "ru-RU,ru;q=0.9",
}


def _extract_reviews_from_html(html: str) -> list[dict]:
    """Достать отзывы из HTML страницы. Пробуем два формата."""
    reviews = []

    # Вариант 1: JSON-LD (schema.org Review) — самый стабильный
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', html, re.DOTALL):
        try:
            data = json.loads(m.group(1))
        except json.JSONDecodeError:
            continue
        candidates = data if isinstance(data, list) else [data]
        for d in candidates:
            for r in (d.get("review") or []):
                text = (r.get("description") or r.get("reviewBody") or "").strip()
                if not text:
                    continue
                rating = None
                rr = r.get("reviewRating") or {}
                try:
                    rating = int(rr.get("ratingValue"))
                except (TypeError, ValueError):
                    pass
                reviews.append({
                    "text": text,
                    "rating": rating,
                    "author": (r.get("author") or {}).get("name", ""),
                    "date": r.get("datePublished", ""),
                })

    # Вариант 2: state-JSON в скриптах страницы
    if not reviews:
        m = re.search(r'window\.__PRELOADED_STATE\s*=\s*({.*?});?\s*</script>', html, re.DOTALL)
        if m:
            try:
                state = json.loads(m.group(1))
                # Ищем список отзывов рекурсивно по ключу "reviews"
                def walk(node):
                    if isinstance(node, dict):
                        if "reviews" in node and isinstance(node["reviews"], list):
                            for r in node["reviews"]:
                                if isinstance(r, dict) and r.get("text"):
                                    reviews.append({
                                        "text": r["text"],
                                        "rating": r.get("rating"),
                                        "author": (r.get("author") or {}).get("name", ""),
                                        "date": r.get("updatedTime") or r.get("time") or "",
                                    })
                        for v in node.values():
                            walk(v)
                    elif isinstance(node, list):
                        for v in node:
                            walk(v)
                walk(state)
            except json.JSONDecodeError:
                pass

    return reviews


def _rating_to_sentiment(rating: int | None, text: str) -> str | None:
    """Если есть оценка — она надёжнее словаря: 1-2 негатив, 3 нейтрально, 4-5 позитив."""
    if rating is None:
        return None  # пусть решает словарный анализатор
    if rating <= 2:
        return "negative"
    if rating >= 4:
        return "positive"
    return "neutral"


def collect_reviews() -> int:
    if not ORG_IDS:
        logger.warning("YANDEX_ORG_ID не задан — сбор с Яндекс.Карт пропущен.")
        return 0

    new_count = 0
    for org_id in ORG_IDS:
        url = f"https://yandex.ru/maps/org/{org_id}/reviews/"
        try:
            resp = httpx.get(url, headers=HEADERS, timeout=20.0, follow_redirects=True)
            if resp.status_code != 200:
                logger.warning(f"Яндекс.Карты org={org_id}: HTTP {resp.status_code} (возможно, капча)")
                continue
            if "captcha" in str(resp.url).lower() or "showcaptcha" in resp.text[:2000].lower():
                logger.warning(f"Яндекс.Карты org={org_id}: показана капча, пропускаем цикл")
                continue

            reviews = _extract_reviews_from_html(resp.text)
            logger.info(f"Яндекс.Карты org={org_id}: найдено отзывов на странице: {len(reviews)}")

            for r in reviews:
                text = r["text"].strip()
                if len(text) < 10:
                    continue
                ext_id = make_external_id("yamaps", org_id, r.get("author", ""), text[:80])
                created = r.get("date") or datetime.now(timezone.utc).replace(tzinfo=None).isoformat()
                if save_mention(
                    source=f"Яндекс.Карты ({ORG_NAME})",
                    text=text,
                    created_at=created,
                    external_id=ext_id,
                    is_b2b=detect_b2b(text),
                    sentiment=_rating_to_sentiment(r.get("rating"), text),
                ):
                    new_count += 1
        except httpx.RequestError as e:
            logger.error(f"Яндекс.Карты org={org_id}: {e}")

    logger.info(f"Яндекс.Карты: +{new_count} новых отзывов")
    return new_count


def run() -> dict:
    return {"yandex_maps_reviews": collect_reviews()}
