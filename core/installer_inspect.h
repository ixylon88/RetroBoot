/* Read-only comparison shared by the standalone observer and the terminal
   HDD warning. A successful comparison never grants a boot or a write. */
#ifdef RB_SETUP_TRIO
#include "installer_trio_check.h"
#endif

/* No value read here is trusted until the complete receipt chain, including
   the final RBHDD00n sector, has been reconstructed byte for byte. */
static const char *approval_source(rb_u16 step)
{
    rb_u16 slot = plan.order[step];
    const rb_setup_target *t = &plan.targets[slot];
    rb_entry_observation *entry = &report.entries[step];
    rb_u32 serial = rb_install_disk_id ^ t->start;
    const char *error;
#ifdef RB_MULTI_ENTRIES
    if (step) {
        rb_u32 lba = PAIR_RUN;
#ifdef RB_SETUP_TRIO
        if (step == 2) { lba = TRIO_RUN; }
#endif
        error = read_sector(lba + FOLLOW_APPROVAL);
        if (error) { return error; }
        rb_copy_bytes((rb_u8 *)&observed, live + 20, sizeof(observed));
        if (!observed.serial || (observed.serial != serial
                && !(t->fat.bits == 16 && RB_INSTALL_IS_DOS(t->os)))) { return RB_RS_WZ_HD_BIND; }
    } else
#endif
    {
        const rb_setup_volume *adopted = rb_trial_volume();
        error = read_sector(SETUP_SAVED + 1);
        if (error) { return error; }
        observed.serial = adopted->serial ? adopted->serial : serial;
        observed.boot_crc = info.vbr_crc;
        rb_copy_bytes((rb_u8 *)observed.trial, live + 20, sizeof(observed.trial));
        rb_copy_bytes((rb_u8 *)observed.sizes, live + 28, sizeof(observed.sizes));
        if (adopted->serial && !equal((const rb_u8 *)adopted, (const rb_u8 *)&observed,
                                      sizeof(observed))) { return RB_RS_WZ_HD_BIND; }
    }
    if (!observed.sizes[0] || !observed.sizes[1] || !observed.sizes[2]) { return RB_RS_WZ_HD_BIND; }
    clear((rb_u8 *)&evidence, sizeof(evidence));
    evidence.serial = observed.serial;
    rb_copy_bytes((rb_u8 *)evidence.trial, (const rb_u8 *)observed.trial, sizeof(evidence.trial));
    rb_copy_bytes((rb_u8 *)evidence.sizes, (const rb_u8 *)observed.sizes, sizeof(evidence.sizes));
    if (!step) { reviewed = evidence; }
    if (entry->slot && !equal((const rb_u8 *)&entry->previous, (const rb_u8 *)&observed,
                               sizeof(observed))) { return RB_RS_IP_CHANGED; }
    entry->previous = observed;
    entry->slot = slot + 1;
    entry->start = t->start;
    entry->sectors = t->end - t->start + 1;
    entry->profile = t->os;
    entry->revision = rb_draft_identity(step, entry->id);
    return 0;
}

static rb_u16 history(int first)
{
    const char *error;
    plan.error_lba = RB_INSTALL_NO_LBA;
    if (rb_draft_verify(&plan, RB_INSTALL_READY)) { return RB_INSPECT_UNSTABLE; }
    if (read_sector(SETUP_SAVED)) { return RB_INSPECT_IO; }
    if (!first && !equal(live, saved, 512)) { return RB_INSPECT_UNSTABLE; }
    rb_copy_bytes(saved, live, 512);
#ifdef RB_MULTI_ENTRIES
#ifdef RB_HDD_OBSERVER
    rb_copy_bytes(menu_sector, hdd_code, 440);
    rb_copy_bytes(menu_sector + 440, MBR + 440, 72);
#endif
#ifdef RB_RESCAN
    if (APPROVED_COUNT == 1 && !equal(saved + 440, MBR + 440, 72)) { return RB_INSPECT_LAYOUT; }
#endif
    error = check_approvals(first, approval_source);
#else
    if (!equal(saved + 440, MBR + 440, 72)) { return RB_INSPECT_LAYOUT; }
    error = approval_source(0);
#endif
    if (error) { return RB_INSPECT_HISTORY; }
    proof();
    if (read_sector(SETUP_SAVED + 1)) { return RB_INSPECT_IO; }
    if (!equal(expected, live, 512)) { return RB_INSPECT_HISTORY; }
#ifdef RB_RESCAN
    if (APPROVED_COUNT == 2 && !equal(menu_sector, views[0], 512)
            && !equal(menu_sector, views[1], 512)) { return RB_INSPECT_SWITCH; }
    if (APPROVED_COUNT == 3 && (observe(!first) || shown.state != RB_MENU_STABLE)) {
        return RB_INSPECT_SWITCH;
    }
#elif defined(RB_SETUP_TRIO)
    if (observe(!first) || shown.state != RB_MENU_STABLE) { return RB_INSPECT_SWITCH; }
#elif defined(RB_MULTI_ENTRIES)
    if (active > PAIR_SECOND) { return RB_INSPECT_SWITCH; }
#endif
    return 0;
}

/* The address and the extent come from the validated plan. A loader or
   file-chain failure still leaves the raw primary header available. */
static rb_u16 inspect_entry(rb_entry_observation *entry, int first)
{
    rb_setup_volume current;
    rb_install_snapshot *s = &plan.base;
    rb_u16 slot = entry->slot - 1;
    const rb_setup_target *t = &plan.targets[slot];
    const rb_setup_volume *old = &entry->previous;
    const char *error;
    rb_u16 flags = 0;
    clear((rb_u8 *)&current, sizeof(current));
    read_failed = 0;
    error = read_target(slot, old->serial);
    if (read_failed) { plan.error_lba = s->error_lba; return RB_INSPECT_IO; }
    current.boot_crc = rb_crc32(boot.sector, 512);
    rb_copy_bytes((rb_u8 *)&current.serial, boot.sector + (t->fat.bits == 16 ? 39 : 67), 4);
    if (current.boot_crc != old->boot_crc) { flags |= RB_CHANGE_VBR; }
    if (current.serial != old->serial) { flags |= RB_CHANGE_SERIAL; }
    if (error) {
        flags |= RB_CHANGE_UNVERIFIED;
    } else {
        rb_copy_bytes((rb_u8 *)current.trial, (const rb_u8 *)evidence.trial, sizeof(current.trial));
        rb_copy_bytes((rb_u8 *)current.sizes, (const rb_u8 *)evidence.sizes, sizeof(current.sizes));
        if (!equal((const rb_u8 *)old->sizes, (const rb_u8 *)current.sizes, sizeof(current.sizes))) {
            flags |= RB_CHANGE_LENGTHS;
        }
        if (!equal((const rb_u8 *)old->trial, (const rb_u8 *)current.trial, sizeof(current.trial))) {
            flags |= RB_CHANGE_CONTENT;
        }
    }
    /* A changed digest cannot identify the particular failing sector. */
    plan.error_lba = RB_INSTALL_NO_LBA;
    if (!first && (flags != entry->changes || error != entry->failure
            || (error && s->error_lba != entry->error_lba)
            || !equal((const rb_u8 *)&current, (const rb_u8 *)&entry->current, sizeof(current)))) {
        return RB_INSPECT_UNSTABLE;
    }
    entry->current = current;
    entry->failure = error;
    entry->error_lba = error ? s->error_lba : RB_INSTALL_NO_LBA;
    entry->changes = flags;
    return 0;
}

#ifdef RB_HDD_OBSERVER
/* Even on a rejected scan, label damage at a fixed EBR without following
   an untrusted link or using its extent to read a filesystem. */
static void table_failure(rb_change_report *out)
{
    rb_u16 i, table;
    for (i = 0; i < 2; ++i) {
        table = 1 + 2 * i;
        if (plan.error_lba == rb_install_table_lba(table)) {
            const rb_u8 *prior = rb_draft_table_tail(table) + 6;
            if (read_sector(plan.error_lba)) { out->status = RB_INSPECT_IO; return; }
            if (live[450] != (prior[4] | 0x10U)) { out->shared[i].status = RB_SHARED_TYPE; }
            else if (!equal(live + 454, prior + 8, 8)) { out->shared[i].status = RB_SHARED_EXTENT; }
            else { out->shared[i].status = RB_SHARED_TABLE; }
        }
    }
}

static rb_u16 __cdecl shared_read(rb_u32 lba, rb_u8 *out, void *opaque)
{
    const rb_partition *p = (const rb_partition *)opaque;
    if (lba != p->start || read_sector(lba)) { return 1; }
    rb_copy_bytes(out, live, 512);
    return 0;
}

static rb_u16 inspect_shared(rb_u16 i, const rb_shared_header *prior, int first)
{
    static const rb_u8 zero[512] = {0};
    rb_shared_observation *result = &report.shared[i];
    rb_shared_header h;
    rb_volume_probe probe;
    const rb_partition *p = &rb_draft_scan()->entries[4 + 2 * i];
    rb_u16 state;
    clear((rb_u8 *)&h, sizeof(h));
    h.start = p->start;
    h.sectors = p->sectors;
    if (rb_probe_volume(&probe, p, shared_read, (void *)p, rb_install_capacity, 0)) {
        if (probe.status == RB_VOLUME_IO) { return RB_INSPECT_IO; }
        if (probe.status == RB_VOLUME_RANGE || probe.status == RB_VOLUME_UNSUPPORTED) {
            return RB_INSPECT_LAYOUT; /* No header was read. */
        }
        if (!equal(live, zero, 512)) { h.bits = 0xffffU; }
    } else {
        h.bits = probe.fat_bits;
        rb_copy_bytes((rb_u8 *)&h.serial, live + (h.bits == 16 ? 39 : 67), 4);
        live[h.bits == 16 ? 37 : 65] = 0; /* DOS volume status. */
    }
    h.boot_crc = rb_crc32(live, 512);
    if (h.bits == 0xffffU) { state = RB_SHARED_INVALID; }
    else if (!prior) { state = RB_SHARED_UNBOUND; }
    else if (prior[i].start != h.start || prior[i].sectors != h.sectors) { state = RB_SHARED_EXTENT; }
    else if (prior[i].bits != h.bits || prior[i].serial != h.serial || prior[i].boot_crc != h.boot_crc) {
        state = RB_SHARED_CHANGED;
    } else { state = RB_SHARED_MATCH; }
    if (!first && !equal((const rb_u8 *)&h, (const rb_u8 *)&result->current, sizeof(h))) {
        return RB_INSPECT_UNSTABLE;
    }
    result->current = h;
    result->status = state;
    return 0;
}

static rb_u16 compare_entries(const rb_shared_header *prior, rb_change_cancel cancel)
#else
static rb_u16 compare_entries(void)
#endif
{
    rb_u16 i, pass, status = history(1);
    for (pass = 0; !status && pass < 2; ++pass) {
        for (i = 0; !status && i < APPROVED_COUNT; ++i) {
#ifdef RB_HDD_OBSERVER
            if (cancel && cancel()) { return RB_INSPECT_CANCELLED; }
#endif
            status = inspect_entry(&report.entries[i], !pass);
        }
#ifdef RB_HDD_OBSERVER
        for (i = 0; !status && i < 2; ++i) { status = inspect_shared(i, prior, !pass); }
        if (!status && cancel && cancel()) { return RB_INSPECT_CANCELLED; }
#endif
        if (!status) { status = history(0); }
    }
    return status;
}

#ifdef RB_RESCAN
static rb_change_cancel during_scan;

int rb_rescan_cancelled(void)
{
    if (!during_scan || !during_scan()) { return 0; }
    report.status = RB_INSPECT_CANCELLED;
    return 1;
}
#endif

#ifdef RB_HDD_OBSERVER
void rb_installer_inspect(rb_change_report *out, const rb_shared_header *prior, rb_change_cancel cancel)
{
    rb_u16 status;
    clear((rb_u8 *)&report, sizeof(report));
    clear((rb_u8 *)out, sizeof(*out));
    out->error_lba = RB_INSTALL_NO_LBA;
    report.status = RB_INSPECT_DEVICE;
#ifdef RB_RESCAN
    during_scan = cancel;
#endif
    status = open_ready() != 0;
#ifdef RB_RESCAN
    during_scan = 0;
#endif
    if (status) {
        out->status = report.status;
        out->error_lba = plan.error_lba;
        if (report.status == RB_INSPECT_LAYOUT) { table_failure(out); }
        return;
    }
    report.bootstrap_changed = !equal(MBR, hdd_code, 440);
    status = compare_entries(prior, cancel);
    if (status) {
        out->status = status;
        if (status != RB_INSPECT_CANCELLED) { out->error_lba = plan.error_lba; }
        return;
    }
    report.count = APPROVED_COUNT;
    report.status = RB_INSPECT_COMPLETE;
    report.error_lba = RB_INSTALL_NO_LBA;
    *out = report;
}
#endif
