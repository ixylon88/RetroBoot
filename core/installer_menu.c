/* Cold observation of an installed three-entry menu. A torn MBR alone can
   describe more than one direction. Only the exact prepared pair may name it. */
#include "installer_menu.h"
#include "mbr_compare.h"
#include "installer_prefix.h"

static rb_u16 position(const rb_u8 views[3][512], const rb_u8 *sector)
{
    rb_u16 i;
    for (i = 0; i < 3; ++i) {
        if (equal(views[i], sector, 512)) { return i; }
    }
    return RB_JOURNAL_NONE;
}

void rb_installer_menu_observe(rb_menu_observation *r, const rb_u8 views[3][512],
                               const rb_u8 *a, const rb_u8 *b, rb_u16 readable,
                               const rb_journal_context *context, const rb_u8 *mbr)
{
    rb_journal_result j;
    rb_u16 from, to, previous, state;
    const rb_u8 *chosen, *older;
    r->state = RB_MENU_BLOCKED;
    r->source = r->target = r->journal_slot = RB_JOURNAL_NONE;
    r->sequence = 0;
    if (equal(views[0], views[1], 512) || equal(views[1], views[2], 512)
            || equal(views[0], views[2], 512)) { return; }
    rb_journal_inspect(&j, a, b, readable, context, mbr);
    if (j.status != RB_JOURNAL_OK) { return; }
    chosen = j.source ? b : a;
    older = j.source ? a : b;
    from = position(views, chosen + 512);
    to = position(views, chosen + 1024);
    if (from == RB_JOURNAL_NONE || to == RB_JOURNAL_NONE) { return; }

    /* The generic reader also accepts two identical copies. Only deployment
       has identical slots here. Every completion keeps the matching prepare
       in the opposite slot, and every new prepare retains the prior end. */
    if (j.record.phase == RB_TX_EMPTY) {
        if (from != 2 || j.observation != RB_TX_BASELINE) { return; }
        state = RB_MENU_STABLE;
    } else {
        if (equal(a, b, 512) || (j.record.sequence == 2 && from != 2)) { return; }
        /* The first prepare (sequence 2) must start on entry 3. During
           the next prepare that origin still survives in the older slot. */
        previous = position(views, older + 512);
        if (previous == RB_JOURNAL_NONE || (j.record.phase == RB_TX_PREPARED
                && j.record.sequence == 3 && previous != 2)) { return; }
        switch (j.observation) {
        case RB_TX_COMMITTED_NEW: state = RB_MENU_STABLE; break;
        case RB_TX_PREPARED_OLD: state = RB_MENU_PREPARED; break;
        case RB_TX_PREPARED_NEW: state = RB_MENU_PENDING_COMMIT; break;
        case RB_TX_DIVERGED:
            if (j.record.phase != RB_TX_PREPARED || !switch_prefix(mbr, views[to], views[from])) { return; }
            state = RB_MENU_INTERRUPTED;
            break;
        default: return;
        }
    }
    r->sequence = j.record.sequence;
    r->journal_slot = j.source;
    r->source = from;
    r->target = to;
    r->state = state;
}
