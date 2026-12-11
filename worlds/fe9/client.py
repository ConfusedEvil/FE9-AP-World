"""Archipelago network client and automatic Dolphin check watcher."""

import asyncio
import json
import os
import subprocess
import zipfile
from dataclasses import dataclass
from typing import Optional

import dolphin_memory_engine

import Utils
from CommonClient import (
    ClientCommandProcessor,
    CommonContext,
    get_base_parser,
    gui_enabled,
    logger,
    server_loop,
)
from NetUtils import ClientStatus

from .checks import flush_pending_checks
from .data import (
    CAMPAIGN_STAGES,
    CHAPTER_17_EXTRA_STAGES,
    GAME_NAME,
    PHYSICAL_REWARD_SITES,
    RECRUITMENTS,
    PATCH_PROTOCOL,
    SUPPORTED_PATCH_PROTOCOLS,
    legacy_chapter_index,
    physical_location,
    recruitment_location,
)
from .delivery import (
    ASSASSIN_PROMOTION_ID,
    DeliveryLedger,
    delivery_is_unlocked,
    has_received_item,
)
from .hook import read_delivery_ready, read_physical_check_markers
from .items import ITEM_NAME_TO_ID
from .locations import LOCATION_NAME_TO_ID
from .launcher import (
    SetupCancelled,
    parse_connection_uri,
    prepare_launch,
    remember_seed,
    resolve_seed_for_uri,
)
from .memory import (
    CampaignTracker,
    find_item_table,
    find_loaded_chapter,
    move_ike_item_to_convoy,
    remove_ap_marker_items,
    read_player_unit_pids,
    read_current_turn,
    validate_game,
)
from .rom import patch_rom


@dataclass(frozen=True)
class SeedInfo:
    slot_name: str
    server: str | None
    seed_token: str
    rom_title: str
    goal: str = "endgame"


class FE9Context(CommonContext):
    game = GAME_NAME
    items_handling = 0b111
    command_processor = None

    def __init__(
        self,
        server_address: Optional[str],
        password: Optional[str],
        seed_info: SeedInfo,
        state_dir: str,
    ):
        super().__init__(server_address, password)
        self.seed_info = seed_info
        self.auth = seed_info.slot_name
        self.dolphin_task: asyncio.Task[None] | None = None
        self.tracker = CampaignTracker()
        state_path = os.path.join(state_dir, f"{seed_info.seed_token}.json")
        self.delivery = DeliveryLedger(state_path, seed_info.seed_token, seed_info.slot_name)
        self.last_blocked_item: str | None = None
        self.pending_checks: set[int] = set()
        self.seen_physical_markers: set[int] = set()
        self.seen_recruitment_locations: set[int] = set()
        self.character_pid_cache: dict[int, str] = {}
        saved_target = Utils.persistent_load().get("fe9", {}).get("delivery_target")
        self.delivery_target = saved_target if saved_target in {"ike", "convoy"} else "ike"

    async def server_auth(self, password_requested: bool = False) -> None:
        if password_requested and not self.password:
            await super().server_auth(password_requested)
        await self.get_username()
        await self.send_connect()

    def make_gui(self):
        ui = super().make_gui()
        ui.base_title = "Archipelago Path of Radiance Client"
        return ui


class FE9CommandProcessor(ClientCommandProcessor):
    def _cmd_fe9_promote(self, target: str = "") -> bool:
        """Use the received Assassin Promotion on Volke."""
        target = target.strip().lower()
        if target != "volke":
            self.output("Usage: /fe9_promote volke (Sothe promotion is disabled)")
            return False
        if not has_received_item(self.ctx.items_received, ASSASSIN_PROMOTION_ID):
            self.output("You have not received the Assassin Promotion yet.")
            return False
        try:
            self.ctx.delivery.choose_assassin_target(target)
        except (RuntimeError, ValueError) as error:
            self.output(str(error))
            return False
        self.output(
            f"Assigned the Assassin Promotion to {target.title()}; it will apply "
            "as soon as that unit is in the loaded roster."
        )
        return True

    def _cmd_fe9_delivery(self, target: str = "") -> bool:
        """Choose visible Ike delivery or direct-to-convoy delivery."""
        target = target.strip().lower()
        if target not in {"ike", "convoy"}:
            logger.info(
                "FE9 delivery target is %s. Use /fe9_delivery ike or /fe9_delivery convoy.",
                self.ctx.delivery_target,
            )
            return False
        self.ctx.delivery_target = target
        Utils.persistent_store("fe9", "delivery_target", target)
        if target == "ike":
            logger.info("New FE9 native rewards will use Ike's visible item-get flow.")
        else:
            logger.info("New FE9 native rewards will be written directly to the convoy.")
        return True

    def _cmd_fe9_send(self, slot_kind: str = "", slot_number: str = "") -> bool:
        """Move an Ike inventory slot to convoy: /fe9_send weapon|item 1-4"""
        if slot_kind not in {"weapon", "item"} or not slot_number.isdigit():
            self.output("Usage: /fe9_send weapon|item 1-4")
            return False
        if not dolphin_memory_engine.is_hooked():
            self.output("Dolphin is not connected yet.")
            return False
        try:
            if not validate_game(dolphin_memory_engine.read_bytes):
                raise RuntimeError("GFEE01 is not loaded in Dolphin")
            destination = move_ike_item_to_convoy(
                dolphin_memory_engine.read_bytes,
                dolphin_memory_engine.write_bytes,
                slot_kind,
                int(slot_number),
            )
        except (RuntimeError, ValueError) as error:
            self.output(f"Could not move Ike's {slot_kind} slot {slot_number}: {error}")
            return False
        convoy_slot = (destination - 0x803200AC) // 8 + 1
        self.output(
            f"Moved Ike's {slot_kind} slot {slot_number} to convoy slot {convoy_slot}."
        )
        return True


FE9Context.command_processor = FE9CommandProcessor


def read_seed_file(path: str | None) -> SeedInfo:
    if not path:
        raise ValueError("a generated .apfe9 player file is required")
    with zipfile.ZipFile(path) as archive:
        manifest = json.loads(archive.read("archipelago.json"))
        payload = json.loads(archive.read("client.json"))
    if payload.get("protocol") not in SUPPORTED_PATCH_PROTOCOLS:
        raise ValueError(
            "unsupported .apfe9 protocol; generate a new player file with a "
            "supported FE9 APWorld"
        )
    slot_name = payload.get("slot_name") or manifest.get("player_name")
    if not slot_name or not payload.get("seed_token") or not payload.get("rom_title"):
        raise ValueError("invalid .apfe9 player metadata")
    return SeedInfo(
        slot_name,
        manifest.get("server") or None,
        payload["seed_token"],
        payload["rom_title"],
        payload.get("goal", "endgame"),
    )


def campaign_goal_reached(ctx: FE9Context) -> bool:
    if ctx.seed_info.goal == "chapter_17":
        # Part 4 is reported clear when the following campaign map loads.
        return ctx.tracker.highest_started > CAMPAIGN_STAGES.index(
            CHAPTER_17_EXTRA_STAGES[-1]
        )
    return (
        ctx.tracker.endgame_reported
        and has_received_item(ctx.items_received, ITEM_NAME_TO_ID["Ragnell"])
    )


async def dolphin_watcher(ctx: FE9Context) -> None:
    connected = False
    waiting_logged = False
    no_map_logged = False
    logger.info("FE9 automatic Dolphin watcher started for %s.", ctx.auth)
    while not ctx.exit_event.is_set():
        try:
            if not dolphin_memory_engine.is_hooked():
                dolphin_memory_engine.hook()
                connected = False
            if not dolphin_memory_engine.is_hooked():
                if not waiting_logged:
                    status = dolphin_memory_engine.get_status()
                    status_name = getattr(status, "name", str(status))
                    if status_name == "notRunning":
                        logger.warning(
                            "Waiting for Dolphin memory access: Dolphin process not found. "
                            "Keep this FE9 client open and start the randomized GFEE01 ISO."
                        )
                    elif status_name == "noEmu":
                        logger.warning(
                            "Waiting for Dolphin memory access: Dolphin was found, but its "
                            "emulated RAM could not be opened. Make sure Dolphin and Archipelago "
                            "run at the same privilege level and that emulation is running."
                        )
                    else:
                        logger.warning(
                            "Waiting for Dolphin memory access (DME status: %s). Keep this FE9 "
                            "client open and start the randomized GFEE01 ISO in Dolphin.",
                            status_name,
                        )
                    waiting_logged = True
                await asyncio.sleep(3)
                continue
            if not connected:
                if not validate_game(dolphin_memory_engine.read_bytes):
                    logger.warning("Dolphin is running, but GFEE01 is not loaded; refusing memory access.")
                    dolphin_memory_engine.un_hook()
                    await asyncio.sleep(3)
                    continue
                logger.info("Connected to Dolphin with Fire Emblem: Path of Radiance (GFEE01).")
                connected = True
                waiting_logged = False

            chapter_index = find_loaded_chapter(dolphin_memory_engine.read_bytes)
            current_turn = (
                read_current_turn(dolphin_memory_engine.read_bytes)
                if chapter_index is not None
                else None
            )
            delivery_ready = (
                chapter_index is not None
                and read_delivery_ready(dolphin_memory_engine.read_bytes)
            )
            physical_markers = read_physical_check_markers(
                dolphin_memory_engine.read_bytes
            )
            new_markers = physical_markers - ctx.seen_physical_markers
            if new_markers:
                for marker in new_markers:
                    chapter, kind, number = PHYSICAL_REWARD_SITES[marker]
                    ctx.pending_checks.add(
                        LOCATION_NAME_TO_ID[physical_location(chapter, kind, number)]
                    )
                ctx.seen_physical_markers.update(new_markers)
                logger.info(
                    "Detected %d chest/village Archipelago check(s).", len(new_markers)
                )
            if chapter_index is not None:
                if ctx.delivery.item_table_address is None:
                    try:
                        ctx.delivery.item_table_address = find_item_table(
                            dolphin_memory_engine.read_bytes
                        )
                    except RuntimeError:
                        pass
            if ctx.delivery.item_table_address is not None:
                remove_ap_marker_items(
                    dolphin_memory_engine.read_bytes,
                    dolphin_memory_engine.write_bytes,
                    ctx.delivery.item_table_address,
                )
            new_checks = ctx.tracker.observe(chapter_index)
            if new_checks:
                ctx.pending_checks.update(new_checks)
                logger.info("Campaign map detected; queued %d check(s).", len(new_checks))
            if chapter_index is not None and chapter_index == ctx.tracker.highest_started:
                player_pids = read_player_unit_pids(
                    dolphin_memory_engine.read_bytes, ctx.character_pid_cache
                )
                recruited_names = []
                for recruitment in RECRUITMENTS:
                    if (
                        recruitment.chapter_index <= legacy_chapter_index(chapter_index)
                        and recruitment.pid in player_pids
                    ):
                        location_id = LOCATION_NAME_TO_ID[
                            recruitment_location(recruitment)
                        ]
                        if location_id not in ctx.seen_recruitment_locations:
                            ctx.seen_recruitment_locations.add(location_id)
                            ctx.pending_checks.add(location_id)
                            recruited_names.append(recruitment.character)
                if recruited_names:
                    logger.info(
                        "Detected manual recruitment check(s): %s.",
                        ", ".join(recruited_names),
                    )
            # CampaignTracker rejects FE9's transient future-map loads. Feed
            # only its accepted active map into restart recovery so a cached
            # bmap name cannot start or reset a delivery attempt.
            if chapter_index is None:
                restarted = ctx.delivery.observe_chapter_attempt(None, None)
            elif chapter_index == ctx.tracker.highest_started:
                restarted = ctx.delivery.observe_chapter_attempt(
                    chapter_index, current_turn
                )
            else:
                restarted = False
            if restarted:
                logger.warning(
                    "FE9 chapter restart detected; restoring Archipelago rewards "
                    "received during the discarded attempt."
                )
            if chapter_index is None:
                if not no_map_logged:
                    logger.info(
                        "Dolphin is connected; waiting for an active FE9 campaign battle map."
                    )
                    no_map_logged = True
            else:
                no_map_logged = False
            reported_checks = await flush_pending_checks(ctx)
            if reported_checks:
                logger.info("Reported %d FE9 check(s) to Archipelago.", len(reported_checks))

            if delivery_is_unlocked(chapter_index, delivery_ready):
                result = ctx.delivery.deliver(
                    ctx.items_received,
                    dolphin_memory_engine.read_bytes,
                    dolphin_memory_engine.write_bytes,
                    convoy_unlocked=True,
                    delivery_target=ctx.delivery_target,
                    # Finish an already-published native request before
                    # honoring a later switch to direct convoy delivery. This
                    # prevents the mailbox and direct path from duplicating it.
                    use_receive_hook=(
                        ctx.delivery_target == "ike"
                        or ctx.delivery.pending_native_index is not None
                    ),
                    current_turn=current_turn,
                )
                if result.delivered_count:
                    details = []
                    if result.inventory_items:
                        details.append(f"Ike: {', '.join(result.inventory_items)}")
                    if result.convoy_items:
                        details.append(f"convoy: {', '.join(result.convoy_items)}")
                    if result.gold_added:
                        details.append(f"+{result.gold_added} gold (total {result.new_gold})")
                    if result.weapon_rank_stage:
                        rank_names = ("D", "C", "B", "A", "S")
                        rank = rank_names[min(result.weapon_rank_stage, len(rank_names)) - 1]
                        details.append(f"party weapon ranks: {rank}")
                    if result.recovered_count:
                        logger.info(
                            "Processed %d item(s), including %d restored after the "
                            "chapter restart%s.",
                            result.delivered_count,
                            result.recovered_count,
                            f": {'; '.join(details)}" if details else "",
                        )
                    else:
                        logger.info(
                            "Delivered %d item(s)%s.",
                            result.delivered_count,
                            f": {'; '.join(details)}" if details else "",
                        )
                if result.promoted_units:
                    logger.info(
                        "Applied AP promotion: %s.", ", ".join(result.promoted_units)
                    )
                if result.repaired_slots:
                    logger.warning(
                        "Removed %d malformed pre-0.5.1 inventory record(s); "
                        "affected native AP rewards are being delivered again.",
                        result.repaired_slots,
                    )
                if result.blocked_item:
                    if result.blocked_item != ctx.last_blocked_item:
                        if result.blocked_reason == "item_table_unavailable":
                            logger.warning(
                                "Waiting to deliver %s: FE9's native item table is not "
                                "loaded yet.",
                                result.blocked_item,
                            )
                        elif result.blocked_reason == "receive_hook_unavailable":
                            logger.error(
                                "Cannot deliver %s: this ISO does not contain the native "
                                "FE9 receive hook. Rebuild it from this lobby's .apfe9 file.",
                                result.blocked_item,
                            )
                        elif result.blocked_reason == "native_popup_pending":
                            logger.info(
                                "Waiting for FE9 to display and accept %s.",
                                result.blocked_item,
                            )
                        elif result.blocked_reason in {
                            "native_popup_rejected", "native_popup_invalid_state"
                        }:
                            logger.error(
                                "FE9 rejected the native delivery request for %s (%s).",
                                result.blocked_item,
                                result.blocked_reason,
                            )
                        else:
                            logger.warning(
                                "Waiting to deliver %s: Ike's matching inventory and the "
                                "convoy are both full.",
                                result.blocked_item,
                            )
                    ctx.last_blocked_item = result.blocked_item
                else:
                    ctx.last_blocked_item = None

            if campaign_goal_reached(ctx) and not ctx.finished_game:
                await ctx.send_msgs([{"cmd": "StatusUpdate", "status": ClientStatus.CLIENT_GOAL}])
                ctx.finished_game = True
        except Exception:
            logger.exception("Dolphin watcher lost its connection")
            if dolphin_memory_engine.is_hooked():
                dolphin_memory_engine.un_hook()
            connected = False
        # A short poll keeps transient AP markers out of enemy inventories
        # before a carrier can be defeated and transfer the marker as loot.
        await asyncio.sleep(0.75)

    if dolphin_memory_engine.is_hooked():
        dolphin_memory_engine.un_hook()


def main(*args: str) -> None:
    Utils.init_logging("Fire Emblem Path of Radiance Client")
    parser = get_base_parser("Archipelago client for Fire Emblem: Path of Radiance")
    parser.add_argument("seed_file", nargs="?", help="Generated .apfe9 player file")
    parser.add_argument("--launch-dolphin", help="Optional Dolphin executable/wrapper to launch as a child")
    parser.add_argument("--dolphin-user", help="Optional Dolphin user directory for the launched process")
    parser.add_argument(
        "--dolphin-process-name",
        help="Windows process name for Dolphin Memory Engine (normally detected automatically)",
    )
    parser.add_argument(
        "--dolphin-delay",
        type=float,
        default=6.0,
        help="Seconds to let the AP client initialize before launching Dolphin (default: 6)",
    )
    parser.add_argument("--rom", help="ROM path used with --launch-dolphin")
    parser.add_argument("--video-backend", help="Optional Dolphin video backend override")
    parser.add_argument("--patch-rom", metavar="CLEAN_ISO", help="Verify and randomize a clean GFEE01 ISO")
    parser.add_argument("--output-rom", metavar="OUTPUT_ISO", help="Output path used with --patch-rom")
    parser.add_argument("--state-dir", help="Directory for the persistent received-item ledger")
    parser.add_argument(
        "--configure-launch",
        action="store_true",
        help="Choose the clean ISO and Dolphin executable again, then rebuild",
    )
    parser.add_argument(
        "--no-auto-launch",
        action="store_true",
        help="Open only the client when a player file is supplied directly",
    )
    parsed = parser.parse_args(args)
    if not 0 <= parsed.dolphin_delay <= 60:
        parser.error("--dolphin-delay must be between 0 and 60 seconds")

    direct_seed_launch = len(args) == 1 and (
        args[0].lower().endswith(".apfe9") or args[0].lower().startswith("archipelago://")
    )
    if parsed.seed_file and parsed.seed_file.lower().startswith("archipelago://"):
        try:
            connect, player_name, uri_password = parse_connection_uri(parsed.seed_file)
            parsed.seed_file = resolve_seed_for_uri(player_name)
        except (OSError, ValueError, SetupCancelled) as error:
            if isinstance(error, SetupCancelled):
                logger.info("Path of Radiance setup was cancelled.")
                return
            Utils.messagebox("Path of Radiance launch error", str(error), error=True)
            parser.error(str(error))
        parsed.connect = parsed.connect or connect
        parsed.password = parsed.password or uri_password

    try:
        seed_info = read_seed_file(parsed.seed_file)
    except (OSError, KeyError, ValueError, zipfile.BadZipFile) as error:
        parser.error(str(error))
    remember_seed(parsed.seed_file)

    auto_launch = (direct_seed_launch or parsed.configure_launch) and not parsed.no_auto_launch
    if auto_launch:
        try:
            plan = prepare_launch(
                parsed.seed_file,
                seed_info.rom_title,
                force_configure=parsed.configure_launch,
            )
        except SetupCancelled:
            logger.info("Path of Radiance setup was cancelled.")
            return
        except (OSError, RuntimeError, ValueError) as error:
            Utils.messagebox("Path of Radiance launch error", str(error), error=True)
            parser.error(str(error))
        parsed.launch_dolphin = plan.dolphin
        parsed.rom = plan.rom

    if parsed.patch_rom:
        if not parsed.output_rom:
            parser.error("--patch-rom requires --output-rom")
        payload = patch_rom(parsed.seed_file, parsed.patch_rom, parsed.output_rom)
        logger.info("Created randomized ISO %s (%s).", parsed.output_rom, payload["seed_token"])
        if not parsed.launch_dolphin:
            return
        parsed.rom = parsed.output_rom

    state_dir = parsed.state_dir or os.path.join(
        os.path.dirname(os.path.abspath(parsed.seed_file)), ".fe9-ap-state"
    )

    if parsed.dolphin_process_name:
        os.environ["DME_DOLPHIN_PROCESS_NAME"] = parsed.dolphin_process_name
    elif parsed.launch_dolphin:
        launched_name = os.path.basename(parsed.launch_dolphin)
        if launched_name and "launcher" not in launched_name.lower() and "updater" not in launched_name.lower():
            os.environ["DME_DOLPHIN_PROCESS_NAME"] = launched_name
    dme_process_name = os.environ.get("DME_DOLPHIN_PROCESS_NAME")

    async def _main() -> None:
        dolphin_process: subprocess.Popen | None = None
        ctx = FE9Context(parsed.connect or seed_info.server, parsed.password, seed_info, state_dir)
        if dme_process_name:
            logger.info("Dolphin Memory Engine process target: %s", dme_process_name)
        ctx.server_task = asyncio.create_task(server_loop(ctx), name="ServerLoop")
        if gui_enabled and not getattr(parsed, "nogui", False):
            ctx.run_gui()
        ctx.run_cli()
        if parsed.launch_dolphin:
            if not parsed.rom:
                parser.error("--launch-dolphin requires --rom")
            if parsed.dolphin_delay:
                logger.info(
                    "Launching Dolphin in %.1f seconds after the FE9 client initializes.",
                    parsed.dolphin_delay,
                )
                await asyncio.sleep(parsed.dolphin_delay)
            dolphin_command = [parsed.launch_dolphin]
            if parsed.dolphin_user:
                dolphin_command += ["--user", os.path.abspath(parsed.dolphin_user)]
            dolphin_command += [
                "--batch",
                "--exec",
                os.path.abspath(parsed.rom),
                "-C",
                "Dolphin.Core.ConfirmStop=False",
            ]
            if parsed.video_backend:
                dolphin_command.append(f"--video_backend={parsed.video_backend}")
            dolphin_process = subprocess.Popen(dolphin_command)
        ctx.dolphin_task = asyncio.create_task(dolphin_watcher(ctx), name="DolphinWatcher")
        await ctx.exit_event.wait()
        ctx.server_address = None
        await ctx.shutdown()
        await ctx.dolphin_task
        if dolphin_process and dolphin_process.poll() is None:
            dolphin_process.terminate()
            try:
                dolphin_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                dolphin_process.kill()
                dolphin_process.wait()

    asyncio.run(_main())


if __name__ == "__main__":
    main(*__import__("sys").argv[1:])
