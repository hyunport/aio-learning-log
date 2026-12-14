"""JSON 저장 과정에서 발생 가능한 오류를 구분한다."""

import json
from pathlib import Path


def save_json(path: Path, data: dict) -> None:
    try:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError as error:
        raise RuntimeError(f"파일을 저장하지 못했습니다: {path}") from error


if __name__ == "__main__":
    target = Path(__file__).with_name("example.json")
    save_json(target, {"destination": "제주", "days": 3})
    print(target.read_text(encoding="utf-8"))

