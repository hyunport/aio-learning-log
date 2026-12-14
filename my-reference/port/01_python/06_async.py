"""asyncio.gather로 서로 독립적인 작업을 동시에 실행한다."""

import asyncio


async def fetch(name: str, delay: float) -> str:
    await asyncio.sleep(delay)
    return f"{name} 완료"


async def main() -> None:
    results = await asyncio.gather(fetch("날씨", 0.2), fetch("호텔", 0.1))
    print(results)


if __name__ == "__main__":
    asyncio.run(main())

