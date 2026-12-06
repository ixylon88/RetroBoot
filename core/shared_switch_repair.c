/* The released shared HDD menu switches profiles with a single write to LBA 0.
   Its enrolled views establish possible endpoints, not a record of the key pressed. */
#include "shared_menu_disk.h"

enum { TAIL = 440, TAIL_BYTES = 512 - TAIL, FIRST_ENTRY = 446 - TAIL, ENTRY_SIZE = 16 };
enum { INTACT, FINISH, ROLLBACK, CHOOSE, COMPLETE_ACTIVATION };
enum { LAST_FILE_BYTES = STAGE_FILE_BYTES - (STAGE_FILE_SECTORS - 1) * 512U };
typedef struct {
    rb_u16 action, slot, choices;
    rb_u8 tail[TAIL_BYTES];
} switch_plan;

static int torn_tail(const rb_u8 *current, const rb_u8 *old, const rb_u8 *next)
{
    rb_u16 i = 0;
    while (i < TAIL_BYTES && current[i] == next[i]) { ++i; }
    return equal(current + i, old + i, TAIL_BYTES - i);
}

static rb_u16 single_slot(rb_u16 mask)
{
    return mask == 1 ? 1 : mask == 2 ? 2 : mask == 4 ? 3 : 0;
}

static int visibility_byte(rb_u16 offset)
{
    if (offset < FIRST_ENTRY || offset >= FIRST_ENTRY + 3 * ENTRY_SIZE) { return 0; }
    offset = (offset - FIRST_ENTRY) % ENTRY_SIZE;
    return offset == 0 || offset == 4;
}

static const char *plan_switch(switch_plan *plan, rb_u16 choice)
{
    const rb_u8 *views[3], *current = disk.live + TAIL;
    rb_u8 hidden[TAIL_BYTES];
    rb_u16 i, j, entry, starts = 0, ends = 0, partial_activation = 0;
    plan->choices = 0;
    /* Recheck the native P3 MBR against its enrolled record before using its tail. */
    if (read_sector(THREE_SAVED, before) || read_sector(THREE_SAVED + 1, after)) { return RB_RS_FP_IO; }
    if (!rb_three_record(&disk, before, after) || !rb_menu_same_tables(after, &disk.target.disk)) {
        return RB_RS_TM_CHANGED;
    }
    views[0] = disk.dos + TAIL; views[1] = disk.saved.mbr + TAIL; views[2] = before + TAIL;
    for (i = 0; i < 3; ++i) {
        if (equal(current, views[i], TAIL_BYTES)) {
            plan->action = INTACT; plan->slot = i + 1;
            return 0;
        }
        /* Construct the exact all-hidden state for this enrolled disk ID and map.
           A cut between setting this slot active and unhiding it has one extra state. */
        entry = FIRST_ENTRY + i * ENTRY_SIZE;
        rb_copy_bytes(hidden, views[i], TAIL_BYTES);
        hidden[entry + 4] |= 0x10;
        if (equal(current, hidden, TAIL_BYTES)) { partial_activation = i + 1; }
        hidden[entry] = 0;
        if (equal(current, hidden, TAIL_BYTES)) { plan->choices |= 1U << i; }
        for (j = 0; j < 3; ++j) {
            if (i != j && torn_tail(current, views[i], views[j])) {
                starts |= 1U << i; ends |= 1U << j;
            }
        }
    }
    if (plan->choices) {
        plan->action = CHOOSE; plan->slot = choice;
        if (!choice) { return 0; }
        if (choice > 3 || !(plan->choices & (1U << (choice - 1)))) { return RB_RS_IP_CHANGED; }
    } else if (choice) { return RB_RS_IP_CHANGED; }
    else if (!ends && partial_activation) {
        plan->action = COMPLETE_ACTIVATION; plan->slot = partial_activation;
    } else {
        if (!ends) { return RB_RS_SM_SWITCH_UNKNOWN; }
        plan->slot = single_slot(ends);
        plan->action = FINISH;
        if (!plan->slot) {
            plan->slot = single_slot(starts);
            if (!plan->slot) { return RB_RS_SM_SWITCH_AMBIGUOUS; }
            plan->action = ROLLBACK;
        }
    }
    rb_copy_bytes(plan->tail, views[plan->slot - 1], TAIL_BYTES);
    /* Only status/type in P1..P3 may change, even when native setup cleared a disk ID. */
    for (i = 0; i < TAIL_BYTES; ++i) {
        if (current[i] != plan->tail[i] && !visibility_byte(i)) {
            return RB_RS_SM_SWITCH_PROTECTED;
        }
    }
    return 0;
}

static const char *review(rb_u16 *drive, int first, rb_u16 choice, switch_plan *plan)
{
    rb_u16 i;
    const char *error = recovery_disk(drive, first, RB_RS_SM_SWITCH_GPT);
    if (!error) { error = layout(); }
    if (error) { return error; }
    /* Compare the deployed file, allocation, directory and shared EBRs. File slack is free. */
    for (i = 0; i < COUNT; ++i) {
        if (i >= STAGE_FILE_SECTORS && i < FAT1) { continue; }
        error = step(i);
        if (error) { return error; }
        if (!equal(live, after, i + 1 == STAGE_FILE_SECTORS ? LAST_FILE_BYTES : 512)) { return RB_RS_SM_LAYOUT; }
    }
    return plan_switch(plan, choice);
}

static rb_u16 choose_profile(rb_u16 choices)
{
    static const char keys[] = "DW8";
    rb_u16 i, key;
    line(RB_RS_SM_SWITCH_HIDDEN);
    for (i = 0; i < 3; ++i) {
        if (choices & (1U << i)) {
            rb_putc(keys[i]); print("  "); print(rb_install_systems[i]); print(" (P");
            rb_putc((rb_u8)('1' + i)); line(")");
        }
    }
    line(RB_RS_SM_SWITCH_CHOOSE);
    for (;;) {
        key = rb_console_key();
        if (key == 27) { return 0; }
        for (i = 0; i < 3; ++i) {
            if (key == keys[i] && (choices & (1U << i))) { return i + 1; }
        }
    }
}

static void show_profile(const switch_plan *plan)
{
    static const char *const descriptions[] = {
        RB_RS_SM_SWITCH_INTACT, RB_RS_SM_SWITCH_FINISH, RB_RS_SM_SWITCH_ROLLBACK,
        RB_RS_SM_SWITCH_SELECTED, RB_RS_SM_SWITCH_RESUME
    };
    rb_u32 id, start, length;
    const rb_u8 *entry = plan->tail + FIRST_ENTRY + (plan->slot - 1) * ENTRY_SIZE;
    rb_copy_bytes((rb_u8 *)&id, reviewed_mbr + TAIL, 4);
    rb_copy_bytes((rb_u8 *)&start, entry + 8, 4);
    rb_copy_bytes((rb_u8 *)&length, entry + 12, 4);
    show_target();
    print("BIOS "); rb_install_hex(disk.target.disk.disk.drive, 2); print("    ");
    print(RB_RS_DISK_ID); rb_putc(' '); rb_install_hex(id, 8); line("");
    print(RB_RS_CAPACITY); count(" ", disk.target.disk.disk.capacity_low);
    count(descriptions[plan->action], plan->slot);
    print(rb_install_systems[plan->slot - 1]); print("    "); print(RB_RS_FP_VOLUME); rb_putc(' ');
    rb_install_hex(start, 8); print(" - "); rb_install_hex(start + length - 1, 8); line("");
}

static void show_flags(const rb_u8 *tail)
{
    rb_install_hex(tail[0], 2); rb_putc('/'); rb_install_hex(tail[4], 2);
}

rb_u16 __cdecl rb_shared_switch_repair(rb_u16 drive)
{
    switch_plan shown, fresh;
    rb_u16 i, shown_variant, offered, choice = 0;
    const char *error;
    rb_menu_screen(); line(RB_RS_SM_SWITCH_TITLE);
    disk.target.disk.error_lba = RB_INSTALL_NO_LBA;
    if (!cache_release(&drive, live)) { error = RB_RS_HM_SOURCE; goto blocked; }
    line(RB_RS_DU_REQUEST);
    if (rb_console_key() != 13) { return 0; }
    error = review(&drive, 1, 0, &shown);
    if (error) { goto blocked; }
    if (shown.action == INTACT) {
        count(RB_RS_SM_SWITCH_INTACT, shown.slot); line("RB SWITCH REPAIR INTACT"); return 0;
    }
    shown_variant = variant;
    if (shown.action == CHOOSE) {
        offered = shown.choices;
        choice = choose_profile(offered);
        if (!choice) { return 0; }
        error = review(&drive, 0, choice, &shown);
        if (error) { goto blocked; }
        if (variant != shown_variant || shown.action != CHOOSE || shown.choices != offered) {
            error = RB_RS_IP_CHANGED; goto blocked;
        }
    }
    show_profile(&shown);
    line(RB_RS_SM_SWITCH_SCOPE);
    for (i = 0; i < 3; ++i) {
        print("P"); rb_putc((rb_u8)('1' + i)); print("  ");
        show_flags(reviewed_mbr + TAIL + FIRST_ENTRY + ENTRY_SIZE * i); print(" -> ");
        show_flags(shown.tail + FIRST_ENTRY + ENTRY_SIZE * i); line("");
    }
    line(RB_RS_SM_REPAIR_CONFIRM);
    if (rb_console_key() != RB_RS_A_YES[0]) { return 0; }
    error = review(&drive, 0, choice, &fresh);
    if (error) { goto blocked; }
    if (variant != shown_variant || fresh.slot != shown.slot || fresh.action != shown.action
            || fresh.choices != shown.choices
            || !equal(shown.tail, fresh.tail, TAIL_BYTES)) { error = RB_RS_IP_CHANGED; goto blocked; }
    rb_copy_bytes(after, reviewed_mbr, TAIL);
    rb_copy_bytes(after + TAIL, fresh.tail, TAIL_BYTES);
    error = rb_dual_write(&disk, 0, 0, reviewed_mbr, after);
    if (error) { goto blocked; }
    count(RB_RS_SM_SWITCH_DONE, fresh.slot); line("RB SWITCH REPAIR PASS");
    return 0;
blocked:
    rb_install_error(error, disk.target.disk.error_lba);
    return 1;
}
