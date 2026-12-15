"""Demo client: shows both Agent Cards, then sends a request to the coordinator.

Start the two agents first (two terminals), then:
    python -m a2a_demo.run_demo
    python -m a2a_demo.run_demo "Someone got phished and entered their VPN password"
"""

import asyncio
import json
import sys

import httpx

from a2a_demo.a2a_common import call_agent

COORDINATOR_URL = "http://localhost:9000"
SECURITY_URL = "http://localhost:9001"
DEFAULT_REQUEST = (
    "I accidentally pushed our production AWS access key to a public GitHub repo "
    "about an hour ago. What should I do?"
)


async def show_card(url: str) -> None:
    async with httpx.AsyncClient(timeout=10) as http:
        card = (await http.get(f"{url}/.well-known/agent-card.json")).json()
    print(f"Agent Card at {url}/.well-known/agent-card.json")
    print(json.dumps(card, indent=2), "\n")


async def main() -> None:
    request = " ".join(sys.argv[1:]) or DEFAULT_REQUEST

    print("STEP 1 - Discovery: each agent publishes its own Agent Card\n")
    await show_card(COORDINATOR_URL)
    await show_card(SECURITY_URL)

    print("STEP 2 - Send the user's request to the Coordinator (over A2A)\n")
    print(f"User: {request}\n")
    print("(Watch the two agent terminals to see them talk to each other...)\n")
    name, answer = await call_agent(COORDINATOR_URL, request)

    print(f"STEP 3 - Answer from '{name}'\n")
    print(answer)


if __name__ == "__main__":
    asyncio.run(main())
