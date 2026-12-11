"""Reliable queuing of campaign checks around Archipelago authentication."""

from typing import Protocol


class CheckContext(Protocol):
    pending_checks: set[int]
    server_locations: set[int]

    async def check_locations(self, locations: set[int]) -> set[int]: ...


async def flush_pending_checks(ctx: CheckContext) -> set[int]:
    """Hold observations until the server has supplied this slot's location state."""
    if not ctx.pending_checks or not ctx.server_locations:
        return set()
    known_checks = ctx.pending_checks & ctx.server_locations
    if not known_checks:
        return set()
    sent = await ctx.check_locations(known_checks)
    # Known-but-already-checked locations do not need another attempt. Missing
    # locations were sent by check_locations above.
    ctx.pending_checks -= known_checks
    return sent
