"""AGENT B - Security Analyst (A2A server on port 9001).

A specialist agent. It knows nothing about the coordinator: it only publishes
its Agent Card and answers whoever sends it an A2A task.

Run:  python -m a2a_demo.security_agent
"""

import asyncio

from a2a.types import AgentSkill

from a2a_demo.a2a_common import serve_agent
from a2a_demo.llm import ask_llm

PORT = 9001

SYSTEM_PROMPT = (
    "You are a senior security analyst. Analyse the security question you receive. "
    "Answer with three short sections: RISKS, SEVERITY (Low/Medium/High/Critical with one-line reason), "
    "and RECOMMENDED ACTIONS (numbered, most urgent first). Be concise and practical."
)


async def handle(request: str) -> str:
    print("-" * 60)
    print(f"[Security Analyst] A2A task received:\n{request}\n")
    answer = await asyncio.to_thread(ask_llm, SYSTEM_PROMPT, request)
    print(f"[Security Analyst] Sending analysis back over A2A ({len(answer)} chars)")
    return answer


if __name__ == "__main__":
    serve_agent(
        name="Security Analyst Agent",
        description="Specialist agent that assesses security risks and recommends mitigations.",
        skill=AgentSkill(
            id="security-analysis",
            name="Security analysis",
            description="Assesses a security incident or risk and recommends mitigations.",
            tags=["security", "risk", "incident"],
            examples=["An API key was committed to a public GitHub repo. What are the risks?"],
        ),
        handler=handle,
        port=PORT,
    )
