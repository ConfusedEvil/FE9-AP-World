import asyncio
from dataclasses import dataclass

from worlds.fe9.checks import flush_pending_checks
from worlds.fe9.delivery import delivery_is_unlocked, has_received_item
from worlds.fe9.items import ITEM_NAME_TO_ID


@dataclass
class FakeReceivedItem:
    item: int


def test_goal_item_detection_requires_ragnell():
    received = [FakeReceivedItem(ITEM_NAME_TO_ID["1,000 Gold"])]
    assert not has_received_item(received, ITEM_NAME_TO_ID["Ragnell"])
    received.append(FakeReceivedItem(ITEM_NAME_TO_ID["Ragnell"]))
    assert has_received_item(received, ITEM_NAME_TO_ID["Ragnell"])


def test_incoming_items_wait_until_chapter_1():
    assert not delivery_is_unlocked(None)
    assert not delivery_is_unlocked(0)
    assert not delivery_is_unlocked(1)
    assert not delivery_is_unlocked(0, delivery_ready=True)
    assert delivery_is_unlocked(1, delivery_ready=True)
    assert not delivery_is_unlocked(30)


class FakeCheckContext:
    def __init__(self):
        self.pending_checks = {10, 11}
        self.server_locations = set()
        self.missing_locations = set()
        self.calls = []

    async def check_locations(self, locations):
        sent = set(locations) & self.missing_locations
        self.calls.append(sent)
        return sent


def test_observed_checks_wait_for_server_location_state():
    ctx = FakeCheckContext()
    assert asyncio.run(flush_pending_checks(ctx)) == set()
    assert ctx.pending_checks == {10, 11}
    assert ctx.calls == []

    ctx.server_locations = {10, 11}
    ctx.missing_locations = {10}
    assert asyncio.run(flush_pending_checks(ctx)) == {10}
    assert ctx.pending_checks == set()
    assert ctx.calls == [{10}]
