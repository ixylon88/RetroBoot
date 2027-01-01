/* Native driver for the independent observer. Only the read side of the
   BIOS and ATA boundary is linked. All input is synthetic and opened rb. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "installer_changes.h"
#include "mbr_ata.h"
#include "ide_pair.h"

static FILE *disk;
static const char *fault;
static rb_u32 target;
static unsigned visits, calls;

void rb_dos_geometry(rb_u16 *g) { g[0] = 973; g[1] = 255; g[2] = 63; }
rb_u16 rb_rescue_probe(rb_rescue_device *d)
{
    memset(d, 0, sizeof(*d));
    d->drive = 0x80; d->mode = 1; d->heads = 255; d->sectors_per_track = 63;
    d->capacity_low = rb_install_capacity;
    return 0;
}
rb_u16 rb_setup_pair_ready(void) { return 0; }
rb_u16 rb_media_check_devices(rb_u8 *detail) { *detail = 0; return 0; }
int rb_ata_identify(rb_ata_identity *d)
{
    memcpy(d->serial, "VB52425105-55555555 ", 20);
    memcpy(d->model, "VBOX HARDDISK                           ", 40);
    d->sectors_low = rb_install_capacity;
    d->sectors_high = 0;
    if (!strcmp(fault, "device")) { d->serial[0] ^= 1; }
    return 1;
}

static rb_u16 sector(rb_u32 lba, rb_u8 *out, int ata)
{
    if (lba >= rb_install_capacity || fseek(disk, (long)lba * 512, SEEK_SET)
            || fread(out, 1, 512, disk) != 512) { abort(); }
    if (lba == target) {
        if (!ata) { ++visits; }
        if (!strcmp(fault, "io")) { return 1; }
        if ((ata && !strcmp(fault, "mirror")) || (visits > 1 && !strcmp(fault, "drift"))) {
            out[0] ^= 1;
        }
    }
    return 0;
}
rb_u16 rb_disk_read(rb_u32 lba, rb_u8 *out, void *opaque)
{
    (void)opaque;
    return sector(lba, out, 0);
}
rb_u16 rb_ata_copy_read(rb_u16 channel, rb_u32 lba, rb_u8 *out)
{
    if (channel) { abort(); }
    return sector(lba, out, 1);
}

static int cancel(void) { return ++calls == target && !strcmp(fault, "cancel"); }

static void inspect(const char *path, rb_change_report *r, const rb_shared_header *prior)
{
    visits = calls = 0;
    disk = fopen(path, "rb");
    if (!disk) { abort(); }
    rb_installer_inspect(r, prior, cancel);
    fclose(disk);
}

static void fields(const rb_setup_volume *v)
{
    printf(" %u %u %u %u %u %u %u", v->serial, v->boot_crc,
           v->trial[0], v->trial[1], v->sizes[0], v->sizes[1], v->sizes[2]);
}

int main(int argc, char **argv)
{
    rb_shared_header prior[2];
    rb_change_report a, b;
    int i, j;
    if (argc != 5 || sizeof(long) < 8) { return 1; }
    fault = "";
    if (strcmp(argv[2], "-")) {
        inspect(argv[2], &a, NULL);
        if (a.status != RB_INSPECT_COMPLETE) { fprintf(stderr, "baseline %d\n", a.status); return 1; }
        for (i = 0; i < 2; ++i) { prior[i] = a.shared[i].current; }
    }
    fault = argv[3];
    target = (rb_u32)strtoul(argv[4], NULL, 10);
    inspect(argv[1], &a, strcmp(argv[2], "-") ? prior : NULL);
    inspect(argv[1], &b, strcmp(argv[2], "-") ? prior : NULL);
    if (memcmp(&a, &b, sizeof(a))) { fprintf(stderr, "non-repeatable report\n"); return 1; }
    printf("%u %u %u %u %u %u\n", a.status, a.count, a.bootstrap_changed, a.error_lba,
           a.shared[0].status, a.shared[1].status);
    for (i = 0; i < a.count; ++i) {
        const rb_entry_observation *e = &a.entries[i];
        printf("%u %u 0x", e->slot, e->profile);
        for (j = 7; j >= 0; --j) { printf("%02X", e->id[j]); }
        printf(" %u %u %u %u", e->revision, e->start, e->sectors, e->changes);
        fields(&e->previous);
        fields(&e->current);
        printf("\n");
    }
    return 0;
}
