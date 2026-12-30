/* Host-only probe. The generated examples contain no OS or device I/O. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "installer_menu.h"

typedef rb_u8 sector[512];
static sector tables[4], views[3];
static rb_u32 lbas[4];
static rb_journal_context context;
static rb_partition_scan scan;
static rb_u8 a[RB_JOURNAL_BYTES], b[RB_JOURNAL_BYTES];
static unsigned long example;

#define CHECK(test) do { if (!(test)) { fprintf(stderr, "Example %lu, line %d: %s\n", \
    example, __LINE__, #test); exit(1); } } while (0)
#define READ(dest) CHECK(fread(&(dest), sizeof(dest), 1, input) == 1)

static rb_u16 read_sector(rb_u32 lba, rb_u8 *out, void *unused)
{
    int i;
    (void)unused;
    for (i = 0; i < 4; ++i) {
        if (lbas[i] == lba) { memcpy(out, tables[i], 512); return 0; }
    }
    return 1;
}

static void check(const rb_u8 *mbr, rb_u16 mask, rb_u16 state, rb_u16 old, rb_u16 next,
                  rb_u16 slot, rb_u32 sequence)
{
    rb_menu_observation r;
    memset(&r, 0x55, sizeof(r));
    rb_installer_menu_observe(&r, views, a, b, mask, &context, mbr);
    CHECK(r.state == state);
    if (state == RB_MENU_BLOCKED) {
        CHECK(r.source == RB_JOURNAL_NONE && r.target == RB_JOURNAL_NONE);
        CHECK(!r.sequence && r.journal_slot == RB_JOURNAL_NONE);
    } else {
        CHECK(r.source == old && r.target == next);
        CHECK(r.sequence == sequence && r.journal_slot == slot);
    }
}

int main(int argc, char **argv)
{
    FILE *input;
    rb_u32 disk_id, sequence;
    sector live;
    rb_u8 test[5];
    rb_u16 from, to, i, state;
    CHECK(argc == 2);
    input = fopen(argv[1], "rb");
    CHECK(input != NULL);
    READ(context.capacity_low);
    READ(disk_id);
    READ(context.media_id);
    READ(lbas);
    READ(tables);
    CHECK(!rb_scan_partitions(&scan, read_sector, NULL, context.capacity_low, 0, disk_id));
    context.scan = &scan;
    context.admin_index = 5;
    context.io_mode = 1;
    while (fread(test, 1, sizeof(test), input) == sizeof(test)) {
        ++example;
        READ(sequence);
        READ(views);
        READ(a);
        READ(b);
        from = test[1];
        to = test[2];
        CHECK(from < 3 && to < 3);
        if (test[0] != RB_MENU_INTERRUPTED) {
            READ(live);
            check(live, test[4], test[0], from, to, test[3], sequence);
            continue;
        }
        for (i = 0; i <= 512; ++i) {
            memcpy(live, views[to], i);
            memcpy(live + i, views[from] + i, 512 - i);
            state = !memcmp(live, views[from], 512) ? RB_MENU_PREPARED
                : !memcmp(live, views[to], 512) ? RB_MENU_PENDING_COMMIT : RB_MENU_INTERRUPTED;
            check(live, 3, state, from, to, test[3], sequence);
        }
    }
    CHECK(feof(input) && !ferror(input));
    fclose(input);
    printf("%lu\n", example);
    return 0;
}
