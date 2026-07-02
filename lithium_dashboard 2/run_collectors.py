"""
Запуск всех сборщиков один раз (для cron или ручного запуска):

    python run_collectors.py            # все сборщики
    python run_collectors.py vk         # только VK
    python run_collectors.py yandex     # только Яндекс.Карты
    python run_collectors.py geo        # только гео-позиции
    python run_collectors.py trends     # только пересчёт трендов

При работе через дашборд (COLLECTORS_ENABLED=true в .env) этот скрипт
запускать не обязательно — сбор идёт фоново внутри приложения.
"""

import sys
import logging

from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("run_collectors")

from collectors import common, vk, yandex_maps, geo, trends  # noqa: E402

COLLECTORS = {
    "vk": vk.run,
    "yandex": yandex_maps.run,
    "geo": geo.run,
    "trends": trends.run,
}


def main():
    common.ensure_tables()

    targets = sys.argv[1:] or list(COLLECTORS.keys())
    results = {}
    for name in targets:
        fn = COLLECTORS.get(name)
        if not fn:
            logger.error(f"Неизвестный сборщик: {name}. Доступны: {', '.join(COLLECTORS)}")
            continue
        logger.info(f"--- Запуск: {name} ---")
        try:
            results.update(fn())
        except Exception as e:
            logger.exception(f"Сборщик {name} упал: {e}")

    logger.info(f"Итог: {results}")


if __name__ == "__main__":
    main()
