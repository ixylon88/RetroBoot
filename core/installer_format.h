/* Identical rendering and zero checks for both installation steps.
   The selected step and writer addresses are fixed by the CD program. */
#ifndef RB_INSTALLER_FORMAT_H
#define RB_INSTALLER_FORMAT_H
#ifdef RB_SETUP_SECOND
#define RB_FORMAT_STEP 1
#else
#define RB_FORMAT_STEP 0
#endif

static void render(rb_u8 *out, const rb_setup_plan *plan, rb_u32 lba)
{
    const rb_setup_target *t = &plan->targets[plan->order[RB_FORMAT_STEP]];
    rb_fat_empty_sector(out, &t->fat, t->start, t->end - t->start + 1,
                        rb_install_disk_id, plan->base.geometry, lba);
}

/* Reserved space, remaining FAT sectors and the complete empty root must be
   zero. Every nonzero metadata sector is checked separately in write order. */
static const char *blank_gaps(rb_setup_plan *plan, rb_u16 first, rb_u16 count)
{
    const rb_setup_target *t = &plan->targets[plan->order[RB_FORMAT_STEP]];
    rb_u32 at = t->start, last = rb_fat_metadata_last(&t->fat), stop;
    rb_u16 i, n, channel, result;
    if (last < at || last >= t->end) { return RB_RS_IP_LAYOUT; }
    while (at <= last) {
        stop = last + 1;
        for (i = first; i < first + count; ++i) {
            if (write_lbas[i] >= at && write_lbas[i] < stop) { stop = write_lbas[i]; }
        }
        while (at < stop) {
            n = stop - at > 32 ? 32 : (rb_u16)(stop - at);
            for (channel = 0; channel < (plan->single ? 1 : 2); ++channel) {
                result = rb_pair_zero_span(at, n, 0x80 + channel);
                if (result) {
                    plan->error_lba = at;
                    if (result > n) { return RB_RS_FR_IO; }
                    plan->error_lba += result - 1;
                    return channel ? RB_RS_WZ_COPY_USED : RB_RS_WZ_USED;
                }
            }
            at += n;
        }
        ++at;
    }
    return 0;
}

#endif
