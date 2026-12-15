"""A2A plumbing shared by both agents (a2a-sdk 1.3).

- serve_agent(): publishes an Agent Card and a JSON-RPC A2A endpoint for one agent.
- call_agent(): the A2A *client* side: discover a card, send a message, read the result.
"""

from typing import Awaitable, Callable

import httpx
import uvicorn
from a2a.client import A2ACardResolver, ClientConfig, create_client
from a2a.helpers import (
    get_artifact_text,
    get_message_text,
    new_task_from_user_message,
    new_text_message,
    new_text_part,
)
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore, TaskUpdater
from a2a.types import (
    AgentCapabilities,
    AgentCard,
    AgentInterface,
    AgentSkill,
    Role,
    SendMessageRequest,
    TaskState,
)
from starlette.applications import Starlette

Handler = Callable[[str], Awaitable[str]]


class HandlerExecutor(AgentExecutor):
    """Turns each incoming A2A task into one call of the agent's handler."""

    def __init__(self, handler: Handler):
        self.handler = handler

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        task = context.current_task or new_task_from_user_message(context.message)
        if context.current_task is None:
            await event_queue.enqueue_event(task)
        updater = TaskUpdater(event_queue=event_queue, task_id=task.id, context_id=task.context_id)
        await updater.start_work(new_text_message("Working on it..."))
        try:
            result = await self.handler(get_message_text(context.message))
        except Exception as exc:
            print(f"[error] {exc!r}")
            await updater.failed(new_text_message(f"Agent failed: {exc}"))
            return
        await updater.add_artifact(
            parts=[new_text_part(text=result, media_type="text/plain")], name="result"
        )
        await updater.complete(new_text_message("Completed."))

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        return


def serve_agent(
    name: str, description: str, skill: AgentSkill, handler: Handler, port: int
) -> None:
    url = f"http://localhost:{port}"
    card = AgentCard(
        name=name,
        description=description,
        version="1.0.0",
        default_input_modes=["text/plain"],
        default_output_modes=["text/plain"],
        capabilities=AgentCapabilities(streaming=False),
        supported_interfaces=[
            AgentInterface(protocol_binding="JSONRPC", url=url, protocol_version="1.0")
        ],
        skills=[skill],
    )
    request_handler = DefaultRequestHandler(
        agent_executor=HandlerExecutor(handler), task_store=InMemoryTaskStore(), agent_card=card
    )
    app = Starlette(
        routes=[*create_agent_card_routes(card), *create_jsonrpc_routes(request_handler, "/")]
    )
    print(f"{name} is running at {url}")
    print(f"Agent Card: {url}/.well-known/agent-card.json\n")
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")


async def call_agent(base_url: str, prompt: str) -> tuple[str, str]:
    """A2A client: discover the remote agent's card, send one message, return (name, text)."""
    async with httpx.AsyncClient(timeout=600) as http:
        card = await A2ACardResolver(httpx_client=http, base_url=base_url).get_agent_card()
        client = await create_client(
            agent=card, client_config=ClientConfig(streaming=False, httpx_client=http)
        )
        request = SendMessageRequest(message=new_text_message(prompt, role=Role.ROLE_USER))
        text = ""
        async for chunk in client.send_message(request):
            if chunk.HasField("task"):
                if chunk.task.status.state == TaskState.TASK_STATE_FAILED:
                    raise RuntimeError(f"{card.name} reported a failed task")
                text = "\n".join(get_artifact_text(a) for a in chunk.task.artifacts)
        if not text:
            raise RuntimeError(f"{card.name} returned no result")
        return card.name, text
