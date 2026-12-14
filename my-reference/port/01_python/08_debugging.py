"""구조화된 로그와 예외 정보를 남겨 원인을 추적한다."""

import logging

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def parse_price(raw: str) -> int:
    logger.info("가격 변환 시작 raw=%r", raw)
    try:
        return int(raw.replace(",", ""))
    except ValueError:
        logger.exception("가격 형식 오류")
        raise


if __name__ == "__main__":
    print(parse_price("120,000"))

