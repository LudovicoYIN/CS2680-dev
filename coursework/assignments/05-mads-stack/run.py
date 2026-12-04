"""Worked reference for the asynchronous jobs exercise, Python 3.11 or newer."""
import asyncio
from collections.abc import Awaitable, Callable


async def run_tasks(tasks: list[Callable[[], Awaitable[None]]], max_concurrent: int) -> None:
    if max_concurrent < 1:
        raise ValueError("max_concurrent must be positive")
    pending = iter(tasks)

    async def worker() -> None:
        for job in pending:
            await job()

    async with asyncio.TaskGroup() as group:
        for _ in range(min(max_concurrent, len(tasks))):
            group.create_task(worker())
