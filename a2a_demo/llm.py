"""One small Azure OpenAI helper shared by both agents.

Settings come from .env (DEMO_ prefix so stale AZURE_OPENAI_* variables
elsewhere on the machine cannot override them).
"""

import os

from dotenv import load_dotenv
from openai import AzureOpenAI

load_dotenv()

client = AzureOpenAI(
    azure_endpoint=os.environ["DEMO_AZURE_OPENAI_ENDPOINT"],
    api_key=os.environ["DEMO_AZURE_OPENAI_API_KEY"],
    api_version="2025-04-01-preview",
    timeout=120,
)
MODEL = os.environ["DEMO_AZURE_OPENAI_DEPLOYMENT"]


def ask_llm(system_prompt: str, user_prompt: str) -> str:
    """Send one system + user message and return the reply text."""
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        max_completion_tokens=8000,
        reasoning_effort="low",  # gpt-5 models reason first; keep that short
    )
    choice = response.choices[0]
    if not choice.message.content:
        raise RuntimeError(f"Model returned no text (finish_reason={choice.finish_reason})")
    return choice.message.content
