"""OpenAI Audio API의 결과를 mp3 파일로 저장한다."""

import os
from pathlib import Path

from dotenv import find_dotenv, load_dotenv
from openai import OpenAI

load_dotenv(find_dotenv(usecwd=True))


def create_speech(text: str, output: Path) -> None:
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    with client.audio.speech.with_streaming_response.create(
        model="gpt-4o-mini-tts",
        voice="alloy",
        input=text,
    ) as response:
        response.stream_to_file(output)


if __name__ == "__main__":
    create_speech("즐거운 여행 되세요.", Path("travel-guide.mp3"))

