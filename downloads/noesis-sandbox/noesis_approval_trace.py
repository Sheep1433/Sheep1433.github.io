import asyncio
import tempfile
from noesis_agent.config import SessionConfig
from noesis_agent.loop import AgentCore
from noesis_agent.tools import Toolset
from noesis_agent.tools.builtins import BashTool
from noesis_ai.base import StreamText
from noesis_ai.mock import MockProvider, tool_call
from noesis_protocol.instructions import ResolveApproval, Shutdown, StartTurn


async def main():
    with tempfile.TemporaryDirectory() as work:
        toolset = Toolset()
        toolset.register(BashTool(work, sandbox="seatbelt", sandbox_network=False))
        provider = MockProvider(
            scripts=[
                [
                    tool_call(
                        "c1", "bash", {"description": "Show marker", "command": "printf TRACE_OK"}
                    )
                ],
                [StreamText("done")],
            ]
        )
        events = []
        core = AgentCore(
            provider=provider,
            config=SessionConfig(
                permission_mode="ask_before_changes", sandbox="seatbelt", sandbox_network=False
            ),
            toolset=toolset,
            sink=events.append,
        )

        async def approve():
            while not any(e.type == "approval_requested" for e in events):
                await asyncio.sleep(0.01)
            req = next(e for e in events if e.type == "approval_requested")
            core.submit(ResolveApproval(approval_id=req.approval_id, decision="approve"))

        async def drive():
            core.submit(StartTurn(blocks=[{"type": "text", "text": "show marker"}]))
            core.submit(Shutdown())

        await asyncio.wait_for(asyncio.gather(core.run(), approve(), drive()), 10)
        for e in events:
            if e.type in (
                "approval_requested",
                "approval_resolved",
                "tool_call_started",
                "tool_call_result",
                "tool_call_completed",
            ):
                print(
                    e.type,
                    getattr(e, "name", ""),
                    getattr(e, "decision", ""),
                    getattr(e, "is_error", ""),
                    repr(getattr(e, "content", "")),
                )


asyncio.run(main())
