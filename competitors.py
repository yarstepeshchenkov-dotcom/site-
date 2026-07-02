"""
Справочник конкурентов LITHIUM — из брифа компании (раздел 10, «Прямые конкуренты»).

Используется:
  - вкладкой «Конкуренты» в дашборде (main.py: /api/competitors) — справочная
    таблица по сегментам с числом собранных промо-постов по каждому, если есть;
  - как источник доменов по умолчанию для гео-трекинга (см. geo.py);
  - как ориентир для донастройки VK_COMPETITOR_GROUPS / YANDEX_ORG_ID вручную.

Поле "domain" заполнено только там, где официальный сайт российского
представительства/дилера найден и подтверждён — эти домены сразу можно
использовать в GEO_BRANDS. У большинства зарубежных брендов нет прямой
розницы в РФ, поэтому поле пустое — трекинг позиций по ним неприменим
(факт рынка, не недоработка).

Поле "vk_group" — screen_name паблика ВК, если известен; пусто, если нет
подтверждённых данных (не гадаем, чтобы не собирать данные не по адресу).

"direct" — три бренда, названных прямыми конкурентами по позиционированию
в брифе (вопрос 6): Leicht, Poliform, Giulia Novars.
"""

SEGMENT_MASS = "mass"
SEGMENT_MID = "middle"
SEGMENT_PREMIUM = "premium"

SEGMENT_LABELS = {
    SEGMENT_MASS: "Масс-маркет",
    SEGMENT_MID: "Средний сегмент",
    SEGMENT_PREMIUM: "Премиум",
}

COMPETITORS = [
    # ---- Масс-маркет ----
    {"name": "Stosa", "country": "Италия", "segment": SEGMENT_MASS, "domain": None, "vk_group": "", "direct": False},
    {"name": "Binova", "country": "Италия", "segment": SEGMENT_MASS, "domain": None, "vk_group": "", "direct": False},
    {"name": "Scavolini", "country": "Италия", "segment": SEGMENT_MASS, "domain": None, "vk_group": "", "direct": False},
    {"name": "Aran", "country": "Италия", "segment": SEGMENT_MASS, "domain": None, "vk_group": "", "direct": False},
    {"name": "Nobilia", "country": "Германия", "segment": SEGMENT_MASS, "domain": None, "vk_group": "", "direct": False},
    {"name": "Nolte (бюджетные серии)", "country": "Германия", "segment": SEGMENT_MASS, "domain": None, "vk_group": "", "direct": False},
    {"name": "Schmidt", "country": "Германия", "segment": SEGMENT_MASS, "domain": None, "vk_group": "", "direct": False},
    {"name": "Мария", "country": "Россия", "segment": SEGMENT_MASS, "domain": "marya.ru", "vk_group": "", "direct": False},

    # ---- Средний сегмент ----
    {"name": "Cesar", "country": "Италия", "segment": SEGMENT_MID, "domain": None, "vk_group": "", "direct": False},
    {"name": "Arrital", "country": "Италия", "segment": SEGMENT_MID, "domain": None, "vk_group": "", "direct": False},
    {"name": "Modulnova", "country": "Италия", "segment": SEGMENT_MID, "domain": None, "vk_group": "", "direct": False},
    {"name": "Arredo3", "country": "Италия", "segment": SEGMENT_MID, "domain": None, "vk_group": "", "direct": False},
    {"name": "Leicht (дорогие серии)", "country": "Германия", "segment": SEGMENT_MID, "domain": None, "vk_group": "", "direct": False},
    {"name": "Beckermann", "country": "Германия", "segment": SEGMENT_MID, "domain": None, "vk_group": "", "direct": False},
    {"name": "Haecker", "country": "Германия", "segment": SEGMENT_MID, "domain": None, "vk_group": "", "direct": False},
    {"name": "Nolte (дорогие серии)", "country": "Германия", "segment": SEGMENT_MID, "domain": None, "vk_group": "", "direct": False},
    {"name": "Silver Home", "country": "Россия", "segment": SEGMENT_MID, "domain": "silverhome.design", "vk_group": "", "direct": False},
    {"name": "Небольшие московские «премиум на заказ»", "country": "Россия", "segment": SEGMENT_MID, "domain": None, "vk_group": "", "direct": False},

    # ---- Премиум ----
    {"name": "Giulia Novars", "country": "Россия", "segment": SEGMENT_PREMIUM, "domain": "giulianovars.ru", "vk_group": "", "direct": True},
    {"name": "Boffi", "country": "Италия", "segment": SEGMENT_PREMIUM, "domain": None, "vk_group": "", "direct": False},
    {"name": "Minotti", "country": "Италия", "segment": SEGMENT_PREMIUM, "domain": None, "vk_group": "", "direct": False},
    {"name": "Arclinea", "country": "Италия", "segment": SEGMENT_PREMIUM, "domain": None, "vk_group": "", "direct": False},
    {"name": "Valcucine", "country": "Италия", "segment": SEGMENT_PREMIUM, "domain": None, "vk_group": "", "direct": False},
    {"name": "Poliform", "country": "Италия", "segment": SEGMENT_PREMIUM, "domain": "poliform-moscow.ru", "vk_group": "", "direct": True},
    {"name": "Ernestomeda", "country": "Италия", "segment": SEGMENT_PREMIUM, "domain": None, "vk_group": "", "direct": False},
    {"name": "Dada", "country": "Италия", "segment": SEGMENT_PREMIUM, "domain": None, "vk_group": "", "direct": False},
    {"name": "Aster", "country": "Италия", "segment": SEGMENT_PREMIUM, "domain": None, "vk_group": "", "direct": False},
    {"name": "Snaidero", "country": "Италия", "segment": SEGMENT_PREMIUM, "domain": None, "vk_group": "", "direct": False},
    {"name": "Eggersmann", "country": "Германия", "segment": SEGMENT_PREMIUM, "domain": None, "vk_group": "", "direct": False},
    {"name": "Bulthaup", "country": "Германия", "segment": SEGMENT_PREMIUM, "domain": None, "vk_group": "", "direct": False},
    {"name": "Poggenpohl", "country": "Германия", "segment": SEGMENT_PREMIUM, "domain": None, "vk_group": "", "direct": False},
    {"name": "SieMatic", "country": "Германия", "segment": SEGMENT_PREMIUM, "domain": None, "vk_group": "", "direct": False},
    {"name": "Warendorf", "country": "Германия", "segment": SEGMENT_PREMIUM, "domain": None, "vk_group": "", "direct": False},
    {"name": "Leicht", "country": "Германия", "segment": SEGMENT_PREMIUM, "domain": "leichtrussia.com", "vk_group": "", "direct": True},
]


def get_direct_competitors() -> list[dict]:
    """Три бренда, названных прямыми конкурентами по позиционированию (бриф, вопрос 6)."""
    return [c for c in COMPETITORS if c["direct"]]


def geo_tracked_brands() -> dict[str, str]:
    """domain -> label для LITHIUM + прямых конкурентов с известным доменом.
    Значение по умолчанию для GEO_BRANDS, если переменная не задана в .env."""
    result = {"lithiumhome.ru": "LITHIUM"}
    for c in get_direct_competitors():
        if c["domain"]:
            result[c["domain"]] = c["name"].upper()
    return result


def vk_tracked_groups() -> list[str]:
    """screen_name пабликов ВК конкурентов, у которых он подтверждён и заполнен
    в COMPETITORS (поле vk_group). Пусто по умолчанию — мы не гадаем screen_name,
    чтобы не собирать данные не по адресу; дополните вручную через VK_COMPETITOR_GROUPS
    в .env или впишите screen_name прямо в collectors/competitors.py."""
    return [c["vk_group"] for c in COMPETITORS if c["vk_group"]]
