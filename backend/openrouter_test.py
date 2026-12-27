
import os
from openai import OpenAI

api_key = os.getenv("OPENROUTER_API_KEY")

if not api_key:
    raise ValueError("OPENROUTER_API_KEY is not configured.")

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=api_key
)

try:
    response = client.chat.completions.create(
        model="openrouter/free",
        messages=[
            {
                "role": "user",
                "content": "You are Twiggy Genie, a food ordering assistant. Introduce yourself in one sentence."
            }
        ]
    )

    print("\nTwiggy Genie response:")
    print(response.choices[0].message.content)

    print("\nModel used:", response.model)

except Exception as e:
    print("OpenRouter API Error:")
    print(e)
