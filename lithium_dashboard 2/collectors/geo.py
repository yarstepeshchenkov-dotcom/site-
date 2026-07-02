"""
Гео-анализ: позиции сайтов в выдаче Яндекса по городам.

Используется ОФИЦИАЛЬНЫЙ Яндекс XML / Search API v1
(https://yandex.cloud/ru/docs/search-api/) — парсить обычную выдачу
Яндекса напрямую нельзя: мгновенная капча.

Настройка (бесплатный лимит запросов есть):
  1. Зарегистрируйтесь в Yandex Cloud, включите Search API.
  2. Получите folder_id и API-ключ.
  3. В .env:
       YANDEX_SEARCH_API_KEY=...
       YANDEX_SEARCH_FOLDER_ID=...
       GEO_SEARCH_QUERY=кухни на заказ
       GEO_BRANDS=lithiumhome.ru:LITHIUM,kuhnimarket.ru:KUHNIMARKET

Формат GEO_BRANDS: домен:метка через запятую. Позиция ищется по домену
в первых 100 результатах выдачи.
"""

import os
import re
import logging
import xml.etree.ElementTree as ET

import httpx

from .common import save_geo_position
from . import competitors as _competitors

logger = logging.getLogger("collectors.geo")

API_KEY = os.getenv("YANDEX_SEARCH_API_KEY", "")
FOLDER_ID = os.getenv("YANDEX_SEARCH_FOLDER_ID", "")
SEARCH_QUERY = os.getenv("GEO_SEARCH_QUERY", "кухни на заказ")

# Регионы Яндекса (lr): https://yandex.ru/dev/xml/doc/dg/reference/regions.html
CITIES = {
    "Москва": 213,
    "Санкт-Петербург": 2,
    "Екатеринбург": 54,
    "Казань": 43,
    "Новосибирск": 65,
}


def _parse_brands() -> dict[str, str]:
    """GEO_BRANDS='domain:label,...' из .env; если не задано — LITHIUM + прямые
    конкуренты из collectors/competitors.py (Leicht, Poliform, Giulia Novars)."""
    raw = os.getenv("GEO_BRANDS", "")
    if not raw.strip():
        from .competitors import geo_tracked_brands
        return geo_tracked_brands()
    result = {}
    for pair in raw.split(","):
        if ":" in pair:
            domain, label = pair.split(":", 1)
            result[domain.strip().lower()] = label.strip()
    return result


def _search_urls(query: str, region_id: int) -> list[str]:
    """Вернуть список URL из выдачи Яндекса (до 100 позиций) через XML API."""
    url = "https://searchapi.api.cloud.yandex.net/v2/web/searchAsync"  # v2 (async) требует ожидания
    # Используем синхронный XML-эндпоинт v1 — проще для позиций:
    url = "https://yandex.ru/search/xml"
    params = {
        "folderid": FOLDER_ID,
        "apikey": API_KEY,
        "query": query,
        "lr": region_id,
        "l10n": "ru",
        "sortby": "rlv",
        "filter": "none",
        "groupby": "attr=d.mode=deep.groups-on-page=100.docs-in-group=1",
    }
    try:
        resp = httpx.get(url, params=params, timeout=25.0)
        if resp.status_code != 200:
            logger.error(f"Yandex XML API: HTTP {resp.status_code}: {resp.text[:200]}")
            return []
        root = ET.fromstring(resp.text)
        err = root.find(".//error")
        if err is not None:
            logger.error(f"Yandex XML API error: {err.text}")
            return []
        urls = []
        for doc in root.iter("doc"):
            u = doc.findtext("url") or ""
            if u:
                urls.append(u)
        return urls
    except (httpx.RequestError, ET.ParseError) as e:
        logger.error(f"Yandex XML API request failed: {e}")
        return []


def _domain_of(url: str) -> str:
    m = re.match(r"https?://(?:www\.)?([^/]+)", url.lower())
    return m.group(1) if m else ""


def collect_positions() -> int:
    if not (API_KEY and FOLDER_ID):
        logger.warning("YANDEX_SEARCH_API_KEY/FOLDER_ID не заданы — гео-анализ пропущен.")
        return 0

    brands = _parse_brands()
    updated = 0
    for city, region_id in CITIES.items():
        urls = _search_urls(SEARCH_QUERY, region_id)
        if not urls:
            continue
        domains = [_domain_of(u) for u in urls]
        for domain, label in brands.items():
            position = None
            for i, d in enumerate(domains, start=1):
                if d.endswith(domain):
                    position = i
                    break
            save_geo_position(city, label, position)
            updated += 1
        logger.info(f"Гео {city}: обработано, найдено доменов в выдаче: {len(domains)}")

    logger.info(f"Гео-анализ: обновлено записей: {updated}")
    return updated


def run() -> dict:
    return {"geo_positions": collect_positions()}
