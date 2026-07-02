"""
Общий код для всех сборщиков данных:
- создание таблиц, если их нет;
- запись с дедупликацией;
- простой анализ тональности для русского текста.
"""

import os
import re
import sqlite3
import hashlib
import logging
from datetime import datetime, timezone
from contextlib import contextmanager

logger = logging.getLogger("collectors")

DB_PATH = os.getenv("DB_PATH", "/root/lithium_bot/data/lithium.db")


# --------------------------------------------------------------------------
# БД
# --------------------------------------------------------------------------

@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def ensure_tables():
    """Создать таблицы, если их нет (совместимо со схемой дашборда)."""
    with get_db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS mentions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT,
            text TEXT,
            sentiment TEXT,
            is_b2b INTEGER DEFAULT 0,
            created_at TEXT,
            viewed INTEGER DEFAULT 0,
            external_id TEXT UNIQUE
        );
        CREATE TABLE IF NOT EXISTS ads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            competitor TEXT,
            title TEXT,
            platform TEXT,
            url TEXT,
            created_at TEXT,
            external_id TEXT UNIQUE
        );
        CREATE TABLE IF NOT EXISTS geo_positions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            city TEXT,
            brand TEXT,
            position INTEGER,
            updated_at TEXT,
            UNIQUE(city, brand)
        );
        CREATE TABLE IF NOT EXISTS trends (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            keyword TEXT UNIQUE,
            mentions_count INTEGER,
            growth_percent REAL,
            updated_at TEXT
        );
        """)
        # Мягкая миграция: добавить external_id в старые таблицы бота, если его нет
        for table in ("mentions", "ads"):
            cols = [r["name"] for r in conn.execute(f"PRAGMA table_info({table})")]
            if "external_id" not in cols:
                try:
                    conn.execute(f"ALTER TABLE {table} ADD COLUMN external_id TEXT")
                    conn.execute(
                        f"CREATE UNIQUE INDEX IF NOT EXISTS idx_{table}_ext ON {table}(external_id)"
                    )
                except sqlite3.Error as e:
                    logger.warning(f"Migration for {table}: {e}")
            if table == "mentions" and "viewed" not in cols:
                try:
                    conn.execute("ALTER TABLE mentions ADD COLUMN viewed INTEGER DEFAULT 0")
                except sqlite3.Error:
                    pass
        conn.commit()


def make_external_id(*parts) -> str:
    """Стабильный ID записи для дедупликации (источник + уникальные поля)."""
    raw = "|".join(str(p) for p in parts)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def save_mention(source: str, text: str, created_at: str, external_id: str,
                 is_b2b: bool = False, sentiment: str | None = None) -> bool:
    """Сохранить упоминание. Возвращает True, если запись новая."""
    if sentiment is None:
        sentiment = analyze_sentiment(text)
    try:
        with get_db() as conn:
            cur = conn.execute(
                "INSERT OR IGNORE INTO mentions (source, text, sentiment, is_b2b, created_at, viewed, external_id) "
                "VALUES (?, ?, ?, ?, ?, 0, ?)",
                (source, text.strip()[:2000], sentiment, int(is_b2b), created_at, external_id),
            )
            conn.commit()
            return cur.rowcount > 0
    except sqlite3.Error as e:
        logger.error(f"save_mention: {e}")
        return False


def save_ad(competitor: str, title: str, platform: str, url: str,
            created_at: str, external_id: str) -> bool:
    try:
        with get_db() as conn:
            cur = conn.execute(
                "INSERT OR IGNORE INTO ads (competitor, title, platform, url, created_at, external_id) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (competitor, title.strip()[:500], platform, url, created_at, external_id),
            )
            conn.commit()
            return cur.rowcount > 0
    except sqlite3.Error as e:
        logger.error(f"save_ad: {e}")
        return False


def save_geo_position(city: str, brand: str, position: int | None):
    now = datetime.now(timezone.utc).replace(tzinfo=None).isoformat()
    try:
        with get_db() as conn:
            conn.execute(
                "INSERT INTO geo_positions (city, brand, position, updated_at) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(city, brand) DO UPDATE SET position=excluded.position, updated_at=excluded.updated_at",
                (city, brand, position, now),
            )
            conn.commit()
    except sqlite3.Error as e:
        logger.error(f"save_geo_position: {e}")


def save_trend(keyword: str, mentions_count: int, growth_percent: float):
    now = datetime.now(timezone.utc).replace(tzinfo=None).isoformat()
    try:
        with get_db() as conn:
            conn.execute(
                "INSERT INTO trends (keyword, mentions_count, growth_percent, updated_at) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(keyword) DO UPDATE SET mentions_count=excluded.mentions_count, "
                "growth_percent=excluded.growth_percent, updated_at=excluded.updated_at",
                (keyword, mentions_count, growth_percent, now),
            )
            conn.commit()
    except sqlite3.Error as e:
        logger.error(f"save_trend: {e}")


# --------------------------------------------------------------------------
# ТОНАЛЬНОСТЬ (rule-based, русский язык)
# --------------------------------------------------------------------------

POSITIVE_MARKERS = [
    "отличн", "прекрасн", "супер", "рекоменду", "довольн", "качествен",
    "быстро", "спасибо", "благодар", "понравил", "лучш", "великолепн",
    "восторг", "советую", "молодцы", "профессионал", "идеальн", "шикарн",
    "красив", "аккуратн", "вовремя", "10 из 10", "5 звезд", "все отлично",
]

NEGATIVE_MARKERS = [
    "плох", "ужас", "кошмар", "недовол", "разочаров", "брак", "обман",
    "задерж", "не рекоменду", "не советую", "хамст", "груб", "испорт",
    "сломал", "царапин", "скол", "жалоб", "верните", "возврат", "суд",
    "претензи", "долго жд", "не отвеча", "игнорир", "отврат", "халтур",
    "переплат", "накрут", "развод", "мошен",
]

B2B_MARKERS = [
    "жк ", "застройщик", "оптом", "опт ", "партнер", "дилер", "тендер",
    "объект", "подряд", "юрлиц", "ооо ", "для офиса", "поставщик",
    "сотрудничеств", "коммерческое предложение", "кп ",
]


def analyze_sentiment(text: str) -> str:
    """Простая тональность по словарям. Возвращает positive/negative/neutral."""
    t = text.lower()
    pos = sum(1 for m in POSITIVE_MARKERS if m in t)
    neg = sum(1 for m in NEGATIVE_MARKERS if m in t)
    # Инверсия при отрицании перед позитивным маркером ("не рекомендую" уже в negative)
    if re.search(r"\bне\s+(отличн|качествен|понравил|довол)", t):
        pos = max(pos - 1, 0)
        neg += 1
    if neg > pos:
        return "negative"
    if pos > neg:
        return "positive"
    return "neutral"


def detect_b2b(text: str) -> bool:
    t = " " + text.lower()
    return any(m in t for m in B2B_MARKERS)
