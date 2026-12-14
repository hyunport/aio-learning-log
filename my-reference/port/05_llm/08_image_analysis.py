"""OpenAI Responses API에 텍스트와 이미지 URL을 함께 전달한다."""

import os

from dotenv import find_dotenv, load_dotenv
from openai import OpenAI

load_dotenv(find_dotenv(usecwd=True))


def analyze_image(image_url: str, question: str) -> str:
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    response = client.responses.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        input=[{
            "role": "user",
            "content": [
                {"type": "input_text", "text": question},
                {"type": "input_image", "image_url": image_url},
            ],
        }],
    )
    return response.output_text


if __name__ == "__main__":
    print("analyze_image(image_url, question)을 호출하세요.")

