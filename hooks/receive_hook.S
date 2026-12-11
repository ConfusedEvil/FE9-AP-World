/*
 * Fire Emblem: Path of Radiance (GFEE01) Archipelago receive hook.
 *
 * The main-loop call at 0x80014E64 is redirected here.  We preserve its
 * original call, then service one client-written mailbox request by invoking
 * FE9's native UnitGetItemShowing event function.  That function owns the
 * normal item popup and the full-inventory decision UI.
 */

    .section .text
    .balign 4
    .global fe9_ap_receive_hook
    .global fe9_ap_mailbox
    .global fe9_ap_item_hook
    .global fe9_ap_check_data
    .global fe9_ap_ike_promotion_usable

    .set IKE_UNIT_ADDRESS, 0x802B14E4
    .set IKE_CHARACTER_POINTER, 0x802B166C
    .set EVENT_STATE_FLAGS, 0x80367110
    .set SELECTED_UNIT_ADDRESS, 0x803307B8
    .set CURRENT_TURN, 0x8033071B
    .set CURRENT_DIFFICULTY, 0x803307AE
    .set EXTRAS_UNLOCK_DATA, 0x80331FC8
    .set MAILBOX_ADDRESS, 0x80004F80
    .set FORCE_DIFFICULTY_CONFIG, 0x80004F7C
    .set PLAYER_PHASE_PROCESS_NAME, 0x8026F643 /* "E_BMapPlph" */

    .set AP_MAGIC, 0x41504639       /* "APF9" */
    .set STATE_PENDING, 1
    .set STATE_RUNNING, 2
    .set STATE_INVOKED, 3
    .set STATE_REJECTED, 4
    .set QUIET_FRAMES_REQUIRED, 180

fe9_ap_receive_hook:
    stwu    1, -0x20(1)
    mflr    0
    stw     0, 0x24(1)

    /* Preserve the retail frame-tail call replaced by the branch hook. */
    bl      ORIGINAL_FRAME_CALL

    /*
     * Keep FE9's legitimate post-game bonuses available on an AP image.
     * The North American save-work buffer contains two flag bytes, a
     * 30-entry playthrough list, and a final 19-bit extras field here.
     * Reapplying the values is safe across title/load transitions and lets
     * FE9's normal save routine persist them with the correct checksum.
     */
    lis     11, EXTRAS_UNLOCK_DATA@h
    ori     11, 11, EXTRAS_UNLOCK_DATA@l
    li      0, -1
    sth     0, 0(11)
    li      9, 1
    addi    10, 11, 2
.Lunlock_playthroughs:
    stb     9, 0(10)
    cmpwi   9, 30
    beq     .Lunlock_tail
    addi    9, 9, 1
    addi    10, 10, 1
    b       .Lunlock_playthroughs
.Lunlock_tail:
    lis     0, 0x0007
    ori     0, 0, 0xFFFF
    stw     0, 0x20(11)

    /* 0xFF preserves FE9's menu choice; 0..3 forces N/H/M/E. */
    lis     10, FORCE_DIFFICULTY_CONFIG@h
    ori     10, 10, FORCE_DIFFICULTY_CONFIG@l
    lbz     0, 0(10)
    cmplwi  0, 0xFF
    beq     .Ldifficulty_done
    lis     10, CURRENT_DIFFICULTY@h
    stb     0, CURRENT_DIFFICULTY@l(10)
.Ldifficulty_done:

    lis     12, MAILBOX_ADDRESS@h
    ori     12, 12, MAILBOX_ADDRESS@l
    lwz     0, 0(12)
    lis     11, AP_MAGIC@h
    ori     11, 11, AP_MAGIC@l
    cmpw    0, 11
    bne     .Lreturn

    /*
     * Publish one authoritative delivery gate for the external client and
     * the native popup path. E_BMapPlph exists only while the battle map is
     * accepting player-phase input, so this excludes preparations, base and
     * intermission screens, enemy/partner phases, and map transitions.
     */
    li      0, 0
    stw     0, 0x18(12)

    lis     11, EVENT_STATE_FLAGS@h
    ori     11, 11, EVENT_STATE_FLAGS@l
    lwz     0, 0(11)
    cmplwi  0, 0
    bne     .Lreset_quiet_frames

    lis     11, SELECTED_UNIT_ADDRESS@h
    ori     11, 11, SELECTED_UNIT_ADDRESS@l
    lwz     0, 0(11)
    cmplwi  0, 0
    bne     .Lreset_quiet_frames

    lis     11, CURRENT_TURN@h
    lbz     0, CURRENT_TURN@l(11)
    cmplwi  0, 0
    beq     .Lreset_quiet_frames

    lis     3, PLAYER_PHASE_PROCESS_NAME@h
    ori     3, 3, PLAYER_PHASE_PROCESS_NAME@l
    bl      PROCESS_FIND
    lis     12, MAILBOX_ADDRESS@h
    ori     12, 12, MAILBOX_ADDRESS@l
    cmplwi  3, 0
    beq     .Lreset_quiet_frames
    li      0, 1
    stw     0, 0x18(12)

    lwz     0, 4(12)
    cmpwi   0, STATE_PENDING
    bne     .Lreturn

    /* The client supplies the loaded IID string pointer, not ItemData. */
    lwz     4, 8(12)
    cmplwi  4, 0
    beq     .Lreject

    /* Require three quiet seconds so back-to-back events cannot race us. */
    lwz     11, 0x10(12)
    addi    11, 11, 1
    stw     11, 0x10(12)
    cmplwi  11, QUIET_FRAMES_REQUIRED
    blt     .Lreturn

    /* Refuse the request until Ike's live unit record exists. */
    lis     11, IKE_CHARACTER_POINTER@h
    ori     11, 11, IKE_CHARACTER_POINTER@l
    lwz     0, 0(11)
    cmplwi  0, 0
    beq     .Lreturn

    li      0, STATE_RUNNING
    stw     0, 4(12)
    sync

    /* FE9 unit slot 1 is Ike. r4 already contains the IID string pointer. */
    li      3, 1
    bl      UNIT_GET_ITEM_SHOWING

    lis     12, MAILBOX_ADDRESS@h
    ori     12, 12, MAILBOX_ADDRESS@l
    cmpwi   3, 1
    bne     .Lreject
    li      0, STATE_INVOKED
    stw     0, 4(12)
    sync
    b       .Lreturn

.Lreject:
    li      0, STATE_REJECTED
    stw     0, 4(12)
    sync
    b       .Lreturn

.Lreset_quiet_frames:
    li      0, 0
    stw     0, 0x10(12)

.Lreturn:
    lwz     0, 0x24(1)
    mtlr    0
    addi    1, 1, 0x20
    blr

    /* Patched per player file: FF = game choice, 00/01/02/03 = N/H/M/E. */
    .org    0x39C
fe9_ap_force_difficulty:
    .byte   0xFF

    /* Keep the ABI fixed so the client can find this without scanning. */
    .org    0x3A0
fe9_ap_mailbox:
    .long   AP_MAGIC                /* +0x00 signature */
    .long   0                       /* +0x04 state */
    .long   0                       /* +0x08 loaded IID string pointer */
    .long   0                       /* +0x0C AP receive sequence */
    .long   0                       /* +0x10 reserved/result */
    .long   0
    .long   0                       /* +0x18 delivery-ready flag */

    /*
     * Scripted chest/village IIDs are IID_APxx, where xx is a hexadecimal
     * physical-check index. The native event registration still enters
     * UnitGetItemShowing, whose first instruction is redirected here.
     */
    .org    0x3C0
fe9_ap_item_hook:
    cmplwi  4, 0
    beq     .Litem_passthrough
    lwz     5, 0(4)
    lis     6, 0x4949             /* "II" */
    ori     6, 6, 0x445F         /* "D_" */
    cmpw    5, 6
    bne     .Litem_passthrough
    lhz     5, 4(4)
    cmplwi  5, 0x4150            /* "AP" */
    bne     .Litem_passthrough

    lbz     5, 6(4)
    cmpwi   5, 0x41
    blt     .Lhigh_digit
    addi    5, 5, -0x37
    b       .Lhigh_done
.Lhigh_digit:
    addi    5, 5, -0x30
.Lhigh_done:
    slwi    5, 5, 4
    lbz     6, 7(4)
    cmpwi   6, 0x41
    blt     .Llow_digit
    addi    6, 6, -0x37
    b       .Llow_done
.Llow_digit:
    addi    6, 6, -0x30
.Llow_done:
    or      5, 5, 6
    cmplwi  5, 59
    bgt     .Litem_passthrough

    lis     7, fe9_ap_check_bits@h
    ori     7, 7, fe9_ap_check_bits@l
    cmplwi  5, 32
    blt     .Lbit_address_done
    addi    5, 5, -32
    addi    7, 7, 4
.Lbit_address_done:
    li      6, 1
    slw     6, 6, 5
    lwz     5, 0(7)
    or      5, 5, 6
    stw     5, 0(7)
    sync

    /* Coin is repurposed as the transient, auto-removed AP pickup marker. */
    lis     4, fe9_ap_marker_iid@h
    ori     4, 4, fe9_ap_marker_iid@l

.Litem_passthrough:
    /* Original UnitGetItemShowing prologue, then resume after patched word. */
    stwu    1, -0x20(1)
    mflr    0
    b       UNIT_GET_ITEM_SHOWING_CONTINUE

    .org    0x470
fe9_ap_check_data:
    .ascii  "APCK"
fe9_ap_check_bits:
    .long   0
    .long   0
fe9_ap_marker_iid:
    .asciz  "IID_COIN"

    /*
     * UFX callback for the repurposed Arms Scroll. The item menu passes the
     * candidate UnitData pointer in r3. Permit only Ike, and only while his
     * current class has a promotion target. The paired effect callback is
     * FE9's retail Master Seal effect, preserving its animation and stat gains.
     */
    .org    0x490
fe9_ap_ike_promotion_usable:
    lis     4, IKE_UNIT_ADDRESS@h
    ori     4, 4, IKE_UNIT_ADDRESS@l
    cmpw    3, 4
    bne     .Like_promotion_unusable
    lwz     4, 0x18C(3)
    lwz     4, 0x0C(4)
    cmplwi  4, 0
    beq     .Like_promotion_unusable
    li      3, 1
    blr
.Like_promotion_unusable:
    li      3, 0
    blr
