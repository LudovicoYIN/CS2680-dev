"""Exercise cancellation while a second job is still waiting for the only worker."""
import asyncio
from run import run_tasks


async def check():
    started = asyncio.Event()
    events = []

    async def first():
        events.append("started")
        started.set()
        try:
            await asyncio.Event().wait()
        finally:
            # Cleanup needs a scheduling turn. An extra cancel here would interrupt it.
            await asyncio.sleep(0.05)
            events.append("cleaned")

    async def second():
        events.append("queued job started")

    runner = asyncio.create_task(run_tasks([first, second], 1))
    await asyncio.wait_for(started.wait(), timeout=2)
    runner.cancel()
    try:
        await asyncio.wait_for(runner, timeout=2)
    except asyncio.CancelledError:
        pass
    assert events == ["started", "cleaned"], events


if __name__ == "__main__":
    asyncio.run(check())
