"""AGENT A - IT Coordinator (A2A server on port 9000, A2A client of Agent B).

Receives a user's IT request, uses its own LLM to write a brief for the
specialist, delegates to the Security Analyst over A2A, then uses its LLM
again to turn the specialist's findings into a final answer.

Run:  python -m a2a_demo.coordinator_agent
"""

import asyncio
import os

from a2a.types import AgentSkill

from a2a_demo.a2a_common import call_agent, serve_agent
from a2a_demo.llm import ask_llm

PORT = 9000
SECURITY_AGENT_URL = os.getenv("SECURITY_AGENT_URL", "http://localhost:9001")

BRIEF_PROMPT = (
    "You are an IT coordinator. Rewrite the user's request as a clear, self-contained "
    "brief for a security analyst: state the situation and the exact questions to answer. "
    "Reply with the brief only, under 120 words."
)

FINAL_PROMPT = (
    "You are an IT coordinator replying to an employee. Using the security analyst's "
    "findings, write a short, friendly answer: a one-line summary, then the steps the "
    "employee should take right now. Mention that the security analyst agent was consulted."
)


async def handle(request: str) -> str:
    print("=" * 60)
    print(f"[Coordinator] User request received:\n{request}\n")

    # 1. Coordinator's own reasoning: decide what to ask the specialist.
    brief = await asyncio.to_thread(ask_llm, BRIEF_PROMPT, request)
    print(f"[Coordinator] Brief written for the specialist:\n{brief}\n")

    # 2. Agent-to-agent call: discover Agent B's card and send it an A2A task.
    print(f"[Coordinator] --A2A--> discovering and calling agent at {SECURITY_AGENT_URL}")
    agent_name, findings = await call_agent(SECURITY_AGENT_URL, brief)
    print(f"[Coordinator] <--A2A-- received findings from '{agent_name}'\n")

    # 3. Coordinator combines the findings into the final answer.
    final = await asyncio.to_thread(
        ask_llm, FINAL_PROMPT, f"Employee request:\n{request}\n\nFindings from {agent_name}:\n{findings}"
    )
    print("[Coordinator] Final answer sent back to the user.")
    return f"{final}\n\n--- Findings from {agent_name} (via A2A) ---\n{findings}"


if __name__ == "__main__":
    serve_agent(
        name="IT Coordinator Agent",
        description="Front-door IT agent that triages requests and delegates to specialist agents over A2A.",
        skill=AgentSkill(
            id="it-triage",
            name="IT request triage",
            description="Handles an employee's IT/security request, consulting specialist agents as needed.",
            tags=["it", "triage", "coordinator"],
            examples=["I accidentally pushed our AWS key to GitHub. What do I do?"],
        ),
        handler=handle,
        port=PORT,
    )
