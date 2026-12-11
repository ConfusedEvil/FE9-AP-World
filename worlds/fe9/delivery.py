"""Persistent, idempotent delivery of Archipelago rewards into FE9."""

import json
import os
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Protocol

from .items import GOLD_VALUES, INVENTORY_REWARDS, ITEM_ID_TO_NAME, ITEM_NAME_TO_ID
from .hook import (
    STATE_EMPTY,
    STATE_INVOKED,
    STATE_PENDING,
    STATE_REJECTED,
    STATE_RUNNING,
    clear_mailbox,
    queue_native_item,
    read_mailbox_state,
    validate_receive_hook,
)
from .memory import (
    add_convoy_item,
    add_gold,
    add_inventory_item,
    apply_party_weapon_rank,
    clear_invalid_inventory_items,
    count_item_instances,
    count_party_item_instances,
    find_item_table,
    item_pointer,
    promote_player_unit,
    read_gold,
    read_u32,
)


class ReceivedItem(Protocol):
    item: int


ITEM_ID_TO_GOLD = {ITEM_NAME_TO_ID[name]: amount for name, amount in GOLD_VALUES.items()}
ITEM_ID_TO_INVENTORY = {
    ITEM_NAME_TO_ID[name]: reward for name, reward in INVENTORY_REWARDS.items()
}
PROGRESSIVE_WEAPON_RANK_ID = ITEM_NAME_TO_ID["Progressive Weapon Rank"]
ASSASSIN_PROMOTION_ID = ITEM_NAME_TO_ID["Assassin Promotion"]
ASSASSIN_TARGETS = {"volke": "PID_VOKE"}


def delivery_is_unlocked(
    chapter_index: int | None, delivery_ready: bool = False
) -> bool:
    """Allow rewards only on an interactive Chapter 1+ player-phase map."""
    return chapter_index is not None and chapter_index >= 1 and delivery_ready


def has_received_item(received_items: Sequence[ReceivedItem], item_id: int) -> bool:
    return any(received.item == item_id for received in received_items)


@dataclass
class DeliveryResult:
    delivered_count: int
    gold_added: int
    new_gold: int | None
    inventory_items: tuple[str, ...] = ()
    convoy_items: tuple[str, ...] = ()
    weapon_rank_stage: int = 0
    rank_units_updated: int = 0
    repaired_slots: int = 0
    blocked_item: str | None = None
    blocked_reason: str | None = None
    promoted_units: tuple[str, ...] = ()
    recovered_count: int = 0


class DeliveryLedger:
    """Store the next AP receive index outside volatile emulator memory."""

    format_version = 6

    def __init__(self, path: str, seed_token: str, slot_name: str):
        self.path = path
        self.seed_token = seed_token
        self.slot_name = slot_name
        self.next_index = 0
        self.replay_index = 0
        self.item_table_address: int | None = None
        self.inventory_validated = False
        self.pending_native_index: int | None = None
        self.pending_native_pointer: int | None = None
        self.pending_before_ike = 0
        self.pending_before_convoy = 0
        self.pending_before_party = 0
        self.assassin_target: str | None = None
        self.attempt_chapter: int | None = None
        self.attempt_start_index = 0
        self.attempt_max_turn = 0
        self.attempt_missing_observations = 0
        self.attempt_unloaded = False
        self.recovery_index: int | None = None
        self.recovery_end_index: int | None = None
        self.attempt_receipts: dict[int, dict[str, int | str]] = {}
        self._load()

    def _load(self) -> None:
        try:
            with open(self.path, encoding="utf-8") as stream:
                payload = json.load(stream)
        except FileNotFoundError:
            return
        except (OSError, ValueError, TypeError):
            return
        stored_format = payload.get("format")
        if (
            stored_format in {1, 2, 3, 4, 5, self.format_version}
            and payload.get("seed_token") == self.seed_token
            and payload.get("slot_name") == self.slot_name
            and isinstance(payload.get("next_index"), int)
            and payload["next_index"] >= 0
        ):
            self.next_index = payload["next_index"]
            if stored_format == 1:
                # Releases through 0.5.0 wrote vanilla absolute pointers even
                # though Yune relocates ItemData. Replay only prior native
                # rewards; gold and progression must not be duplicated.
                self.replay_index = 0
            elif (
                isinstance(payload.get("replay_index"), int)
                and 0 <= payload["replay_index"] <= self.next_index
            ):
                self.replay_index = payload["replay_index"]
            else:
                self.replay_index = self.next_index
            if (
                stored_format in {3, 4, 5, self.format_version}
                and isinstance(payload.get("pending_native_index"), int)
                and payload["pending_native_index"] >= 0
                and isinstance(payload.get("pending_native_pointer"), int)
                and isinstance(payload.get("pending_before_ike"), int)
                and isinstance(payload.get("pending_before_convoy"), int)
            ):
                self.pending_native_index = payload["pending_native_index"]
                self.pending_native_pointer = payload["pending_native_pointer"]
                self.pending_before_ike = payload["pending_before_ike"]
                self.pending_before_convoy = payload["pending_before_convoy"]
                if isinstance(payload.get("pending_before_party"), int):
                    self.pending_before_party = payload["pending_before_party"]
            if payload.get("assassin_target") in ASSASSIN_TARGETS:
                self.assassin_target = payload["assassin_target"]
            if (
                stored_format in {5, self.format_version}
                and isinstance(payload.get("attempt_chapter"), int)
                and payload["attempt_chapter"] >= 0
                and isinstance(payload.get("attempt_start_index"), int)
                and 0 <= payload["attempt_start_index"] <= self.next_index
                and isinstance(payload.get("attempt_max_turn"), int)
                and payload["attempt_max_turn"] >= 0
            ):
                self.attempt_chapter = payload["attempt_chapter"]
                self.attempt_start_index = payload["attempt_start_index"]
                self.attempt_max_turn = payload["attempt_max_turn"]
            if (
                stored_format in {5, self.format_version}
                and isinstance(payload.get("recovery_index"), int)
                and isinstance(payload.get("recovery_end_index"), int)
                and self.attempt_start_index <= payload["recovery_index"]
                <= payload["recovery_end_index"] <= self.next_index
            ):
                self.recovery_index = payload["recovery_index"]
                self.recovery_end_index = payload["recovery_end_index"]
            if stored_format in {5, self.format_version} and isinstance(
                payload.get("attempt_receipts"), dict
            ):
                for raw_index, receipt in payload["attempt_receipts"].items():
                    try:
                        index = int(raw_index)
                    except (TypeError, ValueError):
                        continue
                    if (
                        self.attempt_start_index <= index < self.next_index
                        and isinstance(receipt, dict)
                        and receipt.get("kind") in {"item", "gold"}
                    ):
                        self.attempt_receipts[index] = receipt
            if stored_format == self.format_version:
                self.attempt_unloaded = payload.get("attempt_unloaded") is True

    def _save(self) -> None:
        parent = os.path.dirname(self.path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        temporary = f"{self.path}.tmp"
        payload = {
            "format": self.format_version,
            "seed_token": self.seed_token,
            "slot_name": self.slot_name,
            "next_index": self.next_index,
            "replay_index": self.replay_index,
        }
        if self.pending_native_index is not None:
            payload.update({
                "pending_native_index": self.pending_native_index,
                "pending_native_pointer": self.pending_native_pointer,
                "pending_before_ike": self.pending_before_ike,
                "pending_before_convoy": self.pending_before_convoy,
                "pending_before_party": self.pending_before_party,
            })
        if self.assassin_target is not None:
            payload["assassin_target"] = self.assassin_target
        if self.attempt_chapter is not None:
            payload.update({
                "attempt_chapter": self.attempt_chapter,
                "attempt_start_index": self.attempt_start_index,
                "attempt_max_turn": self.attempt_max_turn,
                "attempt_unloaded": self.attempt_unloaded,
            })
        if self.recovery_index is not None:
            payload.update({
                "recovery_index": self.recovery_index,
                "recovery_end_index": self.recovery_end_index,
            })
        if self.attempt_receipts:
            payload["attempt_receipts"] = {
                str(index): receipt
                for index, receipt in sorted(self.attempt_receipts.items())
            }
        with open(temporary, "w", encoding="utf-8") as stream:
            json.dump(payload, stream, indent=2, sort_keys=True)
            stream.write("\n")
        os.replace(temporary, self.path)

    def observe_chapter_attempt(self, chapter_index: int | None, turn: int | None) -> bool:
        """Detect an FE9 chapter restart and schedule volatile rewards for replay.

        FE9's Restart Chapter action restores the battle-start snapshot while
        Archipelago's receive list and this ledger remain persistent. A return
        to the same map on turn 1 after a sustained unload, or any positive
        turn rollback, identifies that restore without treating normal chapter
        advancement as a restart.
        """
        if chapter_index is None:
            if self.attempt_chapter is not None:
                self.attempt_missing_observations += 1
                if self.attempt_missing_observations >= 2 and not self.attempt_unloaded:
                    # Persist the sustained unload so closing/reopening the AP
                    # client during Restart Chapter cannot lose detection.
                    self.attempt_unloaded = True
                    self._save()
            return False
        if turn is None or not 0 <= turn <= 0xFF:
            raise ValueError(f"invalid FE9 turn value: {turn}")

        if self.attempt_chapter is None or chapter_index != self.attempt_chapter:
            self.attempt_chapter = chapter_index
            self.attempt_start_index = self.next_index
            self.attempt_max_turn = turn
            self.attempt_missing_observations = 0
            self.attempt_unloaded = False
            self.recovery_index = None
            self.recovery_end_index = None
            self.attempt_receipts = {}
            self._save()
            return False

        restarted = (
            turn > 0
            and self.attempt_max_turn > 0
            and (
                turn < self.attempt_max_turn
                or (turn == 1 and self.attempt_unloaded)
            )
        )
        if restarted:
            self.recovery_index = self.attempt_start_index
            self.recovery_end_index = self.next_index
            self.pending_native_index = None
            self.pending_native_pointer = None
            self.pending_before_ike = 0
            self.pending_before_convoy = 0
            self.pending_before_party = 0
            self.inventory_validated = False
            self.attempt_max_turn = turn
            self.attempt_missing_observations = 0
            self.attempt_unloaded = False
            self._save()
            return True

        max_turn_changed = turn > self.attempt_max_turn
        self.attempt_max_turn = max(self.attempt_max_turn, turn)
        self.attempt_missing_observations = 0
        unloaded_changed = self.attempt_unloaded
        self.attempt_unloaded = False
        if max_turn_changed or unloaded_changed:
            self._save()
        return False

    def choose_assassin_target(self, target: str) -> None:
        target = target.lower()
        if target not in ASSASSIN_TARGETS:
            raise ValueError("assassin target must be volke; Sothe promotion is disabled")
        if self.assassin_target is not None and self.assassin_target != target:
            raise RuntimeError(
                f"the Assassin Promotion was already assigned to {self.assassin_target.title()}"
            )
        self.assassin_target = target
        self._save()

    def deliver(
        self,
        received_items: Sequence[ReceivedItem],
        read: Callable[[int, int], bytes],
        write: Callable[[int, bytes], None],
        convoy_unlocked: bool = False,
        delivery_target: str = "ike",
        use_receive_hook: bool = False,
        current_turn: int | None = None,
    ) -> DeliveryResult:
        if delivery_target not in {"ike", "convoy"}:
            raise ValueError(f"invalid FE9 delivery target: {delivery_target}")
        if current_turn is not None and not 0 <= current_turn <= 0xFF:
            raise ValueError(f"invalid FE9 delivery turn: {current_turn}")
        delivered_count = 0
        gold_added = 0
        new_gold = None
        inventory_items: list[str] = []
        convoy_items: list[str] = []
        blocked_item = None
        blocked_reason = None
        repaired_slots = 0
        promoted_units: list[str] = []
        recovered_count = 0
        weapon_rank_stage = sum(
            received.item == PROGRESSIVE_WEAPON_RANK_ID
            for received in received_items[:self.next_index]
        )
        try:
            rank_units_updated = apply_party_weapon_rank(read, write, weapon_rank_stage)
        except (RuntimeError, AssertionError):
            rank_units_updated = 0

        if (
            self.assassin_target is not None
            and has_received_item(received_items, ASSASSIN_PROMOTION_ID)
        ):
            try:
                if promote_player_unit(
                    read,
                    write,
                    ASSASSIN_TARGETS[self.assassin_target],
                    "JID_ASSASSIN",
                ):
                    promoted_units.append(self.assassin_target.title())
            except RuntimeError:
                pass

        def resolve_pointer(item_id: int) -> int:
            nonlocal repaired_slots
            if self.item_table_address is None:
                self.item_table_address = find_item_table(read)
            if not self.inventory_validated:
                repaired_slots += clear_invalid_inventory_items(
                    read, write, self.item_table_address
                )
                self.inventory_validated = True
            return item_pointer(
                self.item_table_address,
                ITEM_ID_TO_INVENTORY[item_id].item_index,
            )

        def deliver_native_direct(item_id: int) -> tuple[str | None, str | None]:
            reward = ITEM_ID_TO_INVENTORY[item_id]
            pointer = resolve_pointer(item_id)
            slot = None
            delivered_to_convoy = False
            if delivery_target == "convoy" and convoy_unlocked:
                slot = add_convoy_item(read, write, pointer, reward.uses)
                delivered_to_convoy = slot is not None
            if slot is None:
                slot = add_inventory_item(
                    read, write, pointer, reward.slot_kind, reward.uses
                )
            if slot is None:
                if not convoy_unlocked:
                    return None, "convoy_locked"
                slot = add_convoy_item(read, write, pointer, reward.uses)
                if slot is None:
                    return None, "convoy_full"
                delivered_to_convoy = True
            return ("convoy" if delivered_to_convoy else "ike"), None

        def deliver_native_hook(
            item_id: int, delivery_index: int
        ) -> tuple[str | None, str | None]:
            if not validate_receive_hook(read):
                return None, "receive_hook_unavailable"
            reward = ITEM_ID_TO_INVENTORY[item_id]
            pointer = resolve_pointer(item_id)
            iid_pointer = read_u32(read, pointer)
            ike_count, convoy_count = count_item_instances(read, pointer)
            party_count = count_party_item_instances(read, pointer)

            if self.pending_native_index == delivery_index:
                baseline = self.pending_before_ike + self.pending_before_convoy
                if ike_count + convoy_count > baseline:
                    destination = (
                        "convoy"
                        if convoy_count > self.pending_before_convoy
                        else "ike"
                    )
                    clear_mailbox(write)
                    self.pending_native_index = None
                    self.pending_native_pointer = None
                    self.pending_before_ike = 0
                    self.pending_before_convoy = 0
                    self.pending_before_party = 0
                    self._save()
                    return destination, None
            else:
                # A persisted ledger is the source of truth. Clear any mailbox
                # request left by a different ledger/seed before publishing the
                # new request and its occurrence baseline.
                clear_mailbox(write)
                self.pending_native_index = delivery_index
                self.pending_native_pointer = pointer
                self.pending_before_ike = ike_count
                self.pending_before_convoy = convoy_count
                self.pending_before_party = party_count
                self._save()
                queue_native_item(write, iid_pointer, delivery_index)
                return None, "native_popup_pending"

            state = read_mailbox_state(read)
            if state == STATE_REJECTED:
                return None, "native_popup_rejected"
            if state == STATE_EMPTY:
                queue_native_item(write, iid_pointer, delivery_index)
            elif state not in {STATE_PENDING, STATE_RUNNING, STATE_INVOKED}:
                return None, "native_popup_invalid_state"
            return None, "native_popup_pending"

        def deliver_native(
            item_id: int, delivery_index: int
        ) -> tuple[str | None, str | None]:
            if use_receive_hook:
                return deliver_native_hook(item_id, delivery_index)
            return deliver_native_direct(item_id)

        def native_count(item_id: int) -> int:
            return count_party_item_instances(read, resolve_pointer(item_id))

        def record_item_receipt(
            delivery_index: int, item_id: int, before: int, after: int
        ) -> None:
            if self.attempt_chapter is not None and delivery_index >= self.attempt_start_index:
                self.attempt_receipts[delivery_index] = {
                    "kind": "item",
                    "item_id": item_id,
                    "before": before,
                    "after": after,
                    **({"turn": current_turn} if current_turn is not None else {}),
                }

        def record_gold_receipt(
            delivery_index: int, item_id: int, before: int, after: int
        ) -> None:
            if self.attempt_chapter is not None and delivery_index >= self.attempt_start_index:
                self.attempt_receipts[delivery_index] = {
                    "kind": "gold",
                    "item_id": item_id,
                    "before": before,
                    "after": after,
                    **({"turn": current_turn} if current_turn is not None else {}),
                }

        # Migrate format-1 ledgers without duplicating gold or rank stages.
        replay_limit = min(self.next_index, len(received_items))
        while self.replay_index < replay_limit:
            item_id = received_items[self.replay_index].item
            if item_id in ITEM_ID_TO_INVENTORY:
                name = ITEM_ID_TO_NAME.get(item_id) or f"item {item_id}"
                try:
                    destination, reason = deliver_native(item_id, self.replay_index)
                except RuntimeError:
                    destination, reason = None, "item_table_unavailable"
                if destination is None:
                    blocked_item = name
                    blocked_reason = reason
                    break
                (convoy_items if destination == "convoy" else inventory_items).append(name)
                delivered_count += 1
            self.replay_index += 1
            self._save()

        if blocked_item is not None:
            return DeliveryResult(
                delivered_count,
                gold_added,
                new_gold,
                tuple(inventory_items),
                tuple(convoy_items),
                weapon_rank_stage,
                rank_units_updated,
                repaired_slots,
                blocked_item,
                blocked_reason,
                tuple(promoted_units),
                recovered_count,
            )

        # FE9's Restart Chapter restores the battle-start save snapshot. Replay
        # only rewards that this ledger applied during the discarded attempt;
        # next_index remains the authoritative Archipelago receive position.
        if self.recovery_index is not None:
            recovery_end = min(self.recovery_end_index or 0, len(received_items))
            while self.recovery_index < recovery_end:
                item_id = received_items[self.recovery_index].item
                name = ITEM_ID_TO_NAME.get(item_id)
                recovered_effect = False
                receipt = self.attempt_receipts.get(self.recovery_index)
                if item_id in ITEM_ID_TO_GOLD:
                    amount = ITEM_ID_TO_GOLD[item_id]
                    current_gold = read_gold(read)
                    # A loaded manual save may already contain the reward. Only
                    # replay when memory exactly matches its pre-delivery value.
                    if (
                        receipt
                        and receipt.get("kind") == "gold"
                        and receipt.get("item_id") == item_id
                        and current_gold == receipt.get("before")
                    ):
                        new_gold = add_gold(read, write, amount)
                        gold_added += amount
                        recovered_effect = True
                elif item_id in ITEM_ID_TO_INVENTORY:
                    should_restore = False
                    try:
                        current_count = native_count(item_id)
                        receipt_turn = receipt.get("turn") if receipt else None
                        turn_allows_restore = (
                            not isinstance(receipt_turn, int)
                            or current_turn is None
                            or current_turn == 1
                            or current_turn < receipt_turn
                        )
                        should_restore = self.pending_native_index == self.recovery_index or bool(
                            receipt
                            and receipt.get("kind") == "item"
                            and receipt.get("item_id") == item_id
                            and turn_allows_restore
                            and current_count <= int(receipt.get("before", -1))
                        )
                    except RuntimeError:
                        current_count = 0
                    if should_restore:
                        try:
                            destination, blocked_reason = deliver_native(
                                item_id, self.recovery_index
                            )
                        except RuntimeError:
                            destination, blocked_reason = None, "item_table_unavailable"
                        if destination is None:
                            blocked_item = name
                            break
                        target = convoy_items if destination == "convoy" else inventory_items
                        target.append(name or f"item {item_id}")
                        recovered_effect = True

                self.recovery_index += 1
                if recovered_effect:
                    recovered_count += 1
                    delivered_count += 1
                self._save()

            if self.recovery_index >= recovery_end:
                self.recovery_index = None
                self.recovery_end_index = None
                self._save()

        if blocked_item is not None:
            return DeliveryResult(
                delivered_count,
                gold_added,
                new_gold,
                tuple(inventory_items),
                tuple(convoy_items),
                weapon_rank_stage,
                rank_units_updated,
                repaired_slots,
                blocked_item,
                blocked_reason,
                tuple(promoted_units),
                recovered_count,
            )

        while self.next_index < len(received_items):
            item_id = received_items[self.next_index].item
            name = ITEM_ID_TO_NAME.get(item_id)
            if item_id in ITEM_ID_TO_GOLD:
                amount = ITEM_ID_TO_GOLD[item_id]
                before_gold = read_gold(read)
                new_gold = add_gold(read, write, amount)
                gold_added += amount
                record_gold_receipt(self.next_index, item_id, before_gold, new_gold)
            elif item_id == PROGRESSIVE_WEAPON_RANK_ID:
                weapon_rank_stage += 1
                rank_units_updated += apply_party_weapon_rank(
                    read, write, weapon_rank_stage
                )
            elif item_id in ITEM_ID_TO_INVENTORY:
                try:
                    before_count = (
                        self.pending_before_party
                        if self.pending_native_index == self.next_index
                        else native_count(item_id)
                    )
                except RuntimeError:
                    before_count = 0
                try:
                    destination, blocked_reason = deliver_native(item_id, self.next_index)
                except RuntimeError:
                    destination, blocked_reason = None, "item_table_unavailable"
                if destination is None:
                    blocked_item = name
                    break
                target = convoy_items if destination == "convoy" else inventory_items
                target.append(name or f"item {item_id}")
                record_item_receipt(
                    self.next_index, item_id, before_count, native_count(item_id)
                )

            # Locked chapter tokens and foreign/unknown item IDs have no local
            # memory effect, but still advance the receive ledger.
            self.next_index += 1
            self.replay_index = self.next_index
            delivered_count += 1
            self._save()

        return DeliveryResult(
            delivered_count,
            gold_added,
            new_gold,
            tuple(inventory_items),
            tuple(convoy_items),
            weapon_rank_stage,
            rank_units_updated,
            repaired_slots,
            blocked_item,
            blocked_reason,
            tuple(promoted_units),
            recovered_count,
        )
