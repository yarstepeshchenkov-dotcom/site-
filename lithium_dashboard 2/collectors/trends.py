"""
Тренды: считаются из РЕАЛЬНО собранных упоминаний (не мок).

Логика: по каждому отслеживаемому ключевому слову считаем, сколько раз оно
встречается в текстах упоминаний за последние 7 дней и за предыдущие 7 дней,
и выводим рост в процентах. Это честная метрика на ваших собственных данных —
она наполняется по мере работы сборщиков VK/Карт.

Ключевые слова задаются в .env:
  TREND_KEYWORDS=кухня на заказ,кухня премиум,кухонный гарнитур,кухни киров

Опционально: если у вас есть доступ к API Яндекс.Вордстата
(https://yandex.ru/dev/wordstat/ — выдаётся по заявке), можно заменить
источник на него — точка расширения отмечена в коде (fetch_wordstat).
"""

import os
import logging
from datetime import datetime, timedelta, timezone

from .common import get_db, save_trend

logger = logging.getLogger("collectors.trends")

KEYWORDS = [k.strip().lower() for k in os.getenv(
    "TREND_KEYWORDS",
    "кухня на заказ,кухня премиум,кухонный гарнитур,рассрочка,дизайн-проект"
).split(",") if k.strip()]


def _count_mentions_with_keyword(keyword: str, since: str, until: str) -> int:
    try:
        with get_db() as conn:
            row = conn.execute(
                "SELECT COUNT(*) c FROM mentions "
                "WHERE lower(text) LIKE ? AND created_at >= ? AND created_at < ?",
                (f"%{keyword}%", since, until),
            ).fetchone()
            return row["c"] if row else 0
    except Exception as e:
        logger.error(f"trend count '{keyword}': {e}")
        return 0


def collect_trends() -> int:
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    week_ago = (now - timedelta(days=7)).isoformat()
    two_weeks_ago = (now - timedelta(days=14)).isoformat()
    now_iso = now.isoformat()

    updated = 0
    for kw in KEYWORDS:
        current = _count_mentions_with_keyword(kw, week_ago, now_iso)
        previous = _count_mentions_with_keyword(kw, two_weeks_ago, week_ago)

        if previous == 0:
            growth = 100.0 if current > 0 else 0.0
        else:
            growth = round((current - previous) / previous * 100, 1)

        save_trend(kw, current, growth)
        updated += 1

    logger.info(f"Тренды: обновлено ключевых слов: {updated}")
    return updated


# Точка расширения: официальный API Вордстата (доступ по заявке Яндекса).
# def fetch_wordstat(keyword: str) -> dict:
#     ...


def run() -> dict:
    return {"trends": collect_trends()}
