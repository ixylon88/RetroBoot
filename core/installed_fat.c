/* Read-only inspection of the installed system on the released OSR2/P2 disk. */
#include "installed_fat.h"
#include "fingerprint.h"
#include "mbr_compare.h"
#include "rescue_text.h"
#ifdef RB_THREE_MENU
#include "three_text.h"
#endif
#ifdef RB_SETUP_RESTART
/* The restart application handles all three slots with the same diagnostics. */
#define VOLUME_ERROR RB_RS_WZ_RESTART_VOLUME
#define FILES_ERROR RB_RS_WZ_RESTART_FILES
#elif defined(RB_INSTALLED_FAT16)
#include "dual_view.h"
#include "dual_text.h"
#define VOLUME_ERROR RB_RS_DU_VOLUME
#define FILES_ERROR RB_RS_DU_FILES
#else
#define VOLUME_ERROR RB_RS_IB_VOLUME
#define FILES_ERROR RB_RS_IB_FILES
#endif

static const char names[3][12] = {"IO      SYS", "MSDOS   SYS", "COMMAND COM"};
typedef struct {
    rb_install_snapshot *disk;
    rb_sector_reader read;
    rb_u32 cached, first[3], size[3];
    rb_u8 fat[2][512], sector[512];
} fat_reader;
#ifdef RB_SETUP_SECOND
/* F4 reads only the installed first target. The two mutually exclusive
   readers can reuse a single workspace in the 64 KiB CD application. */
#define fs rb_second_fat_workspace
#ifdef RB_INSTALLED_FAT16
extern fat_reader fs;
#else
fat_reader fs;
#endif
#else
static fat_reader fs;
#endif

static rb_u16 word(const rb_u8 *p)
{
    return p[0] | ((rb_u16)p[1] << 8);
}

static rb_u32 dword(const rb_u8 *p)
{
    return word(p) | ((rb_u32)word(p + 2) << 16);
}

static rb_u16 __cdecl staged_read(rb_u32 lba, rb_u8 *out, void *opaque)
{
    rb_u16 i;
    if (lba != fs.disk->start) { return 1; }
    for (i = 0; i < 512; ++i) { out[i] = ((const rb_u8 *)opaque)[i]; }
    return 0;
}

static int valid_cluster(rb_u32 n)
{
#ifdef RB_INSTALLED_FAT16
    if (n >= 0xfff0U) { return 0; }
#endif
    return n >= 2 && n <= fs.disk->fat.clusters + 1;
}

/* Only inspect the link used by this walk. The two FATs' reserved high
   nibbles and unrelated entries do not participate in the comparison. */
static int next_cluster(rb_u32 n, rb_u32 *next)
{
#ifdef RB_INSTALLED_FAT16
    rb_u32 index = n / 256;
    rb_u16 offset = (rb_u16)(n % 256) * 2;
#else
    rb_u32 index = n / 128;
    rb_u16 offset = (rb_u16)(n % 128) * 4;
#endif
    if (fs.cached != index) {
        if (fs.read(fs.disk->fat.fat1 + index, fs.fat[0], fs.disk)
                || fs.read(fs.disk->fat.fat2 + index, fs.fat[1], fs.disk)) { return 0; }
        fs.cached = index;
    }
#ifdef RB_INSTALLED_FAT16
    *next = word(fs.fat[0] + offset);
    fs.disk->error_lba = fs.disk->fat.fat1 + index;
    if (*next != word(fs.fat[1] + offset)) { return 0; }
    if (*next >= 0xfff8U) { *next = 0x0fffffffUL; return 1; }
    return valid_cluster(*next);
#else
    *next = dword(fs.fat[0] + offset) & 0x0fffffffUL;
    fs.disk->error_lba = fs.disk->fat.fat1 + index;
    return *next == (dword(fs.fat[1] + offset) & 0x0fffffffUL)
        && (valid_cluster(*next) || *next >= 0x0ffffff8UL);
#endif
}

static int directory_entries(int *end)
{
    rb_u16 offset, i;
    for (offset = 0; offset < 512; offset += 32) {
        const rb_u8 *e = fs.sector + offset;
        if (!e[0]) { *end = 1; break; }
        if (e[0] == 0xe5 || (e[11] & 0x18)) { continue; } /* deleted, LFN, label or directory */
        for (i = 0; i < 3; ++i) {
            if (!equal(e, (const rb_u8 *)names[i], 11)) { continue; }
            if (fs.first[i] || (e[11] & 0xc0)) { return 0; }
#ifdef RB_INSTALLED_FAT16
            fs.first[i] = word(e + 26);
#else
            fs.first[i] = ((rb_u32)word(e + 20) << 16) | word(e + 26);
#endif
            fs.size[i] = dword(e + 28);
            if (!valid_cluster(fs.first[i]) || !fs.size[i]) { return 0; }
        }
    }
    return 1;
}

/* Check loops early, including in a file with a corrupt, oversized length. */
typedef struct { rb_u32 anchor, span, distance; } cycle_check;

static void start_chain(cycle_check *c, rb_u32 first)
{
    c->anchor = first; c->span = 1; c->distance = 0;
}

static int advance(cycle_check *c, rb_u32 next)
{
    if (next == c->anchor) { return 0; }
    if (++c->distance == c->span) { c->anchor = next; c->distance = 0; c->span *= 2; }
    return 1;
}

static int fingerprint_io(rb_installed_reference *ref, rb_u32 cluster, rb_u32 *bytes_left)
{
    rb_u32 lba = fs.disk->fat.data + (cluster - 2) * fs.disk->fat.spc;
    rb_u16 i, used;
    for (i = 0; i < fs.disk->fat.spc && *bytes_left; ++i) {
        if (fs.read(lba + i, fs.sector, fs.disk)) { return 0; }
        used = *bytes_left >= 512 ? 512 : (rb_u16)*bytes_left;
        /* Only bytes below the directory length belong to the file. */
        clear(fs.sector + used, 512 - used);
        rb_fingerprint_sector(ref->digest, lba + i, fs.sector);
#ifdef RB_SETUP_RESTART
        rb_fingerprint_sector(ref->trial, lba + i, fs.sector);
#endif
        *bytes_left -= used;
    }
    return 1;
}

static int system_files(rb_u32 root, rb_installed_reference *ref)
{
    rb_u32 n = root, next, last[4], remaining, bytes_left;
    cycle_check cycle;
    rb_u16 i, other;
    int end = 0;
#ifdef RB_INSTALLED_FAT16
    for (n = fs.disk->fat.root; !end && n < fs.disk->fat.data; ++n) {
        if (fs.read(n, fs.sector, fs.disk) || !directory_entries(&end)) { return 0; }
    }
    last[0] = 0; /* The fixed root occupies no data cluster. */
#else
    start_chain(&cycle, root);
    for (;;) {
        rb_u32 first_sector = fs.disk->fat.data + (n - 2) * fs.disk->fat.spc;
        for (i = 0; !end && i < fs.disk->fat.spc; ++i) {
            if (fs.read(first_sector + i, fs.sector, fs.disk) || !directory_entries(&end)) { return 0; }
        }
        if (!next_cluster(n, &next)) { return 0; }
        if (next >= 0x0ffffff8UL) { break; }
        if (!advance(&cycle, next)) { return 0; }
        n = next;
    }
    last[0] = n;
#endif
    for (i = 0; i < 3; ++i) {
        n = fs.first[i];
        if (!n) { return 0; }
        start_chain(&cycle, n);
        bytes_left = fs.size[i];
#ifdef RB_SETUP_RESTART
        ref->sizes[i] = bytes_left;
#endif
        remaining = (fs.size[i] - 1) / (fs.disk->fat.spc * 512UL) + 1;
        if (remaining > fs.disk->fat.clusters) { return 0; }
        do {
            if (!next_cluster(n, &next)) { return 0; }
            if ((next >= 0x0ffffff8UL) != (remaining == 1)) { return 0; }
            if (remaining > 1 && !advance(&cycle, next)) { return 0; }
#if defined(RB_INSTALLED_FAT16) || defined(RB_SETUP_RESTART)
            if (!fingerprint_io(ref, n, &bytes_left)) { return 0; }
#else
            if (i == 0 && !fingerprint_io(ref, n, &bytes_left)) { return 0; }
#endif
            last[i + 1] = n;
            n = next;
        } while (--remaining);
        /* Singly linked chains that merge necessarily have the same tail. */
        for (other = 0; other <= i; ++other) {
            if (last[other] == last[i + 1]) { return 0; }
        }
    }
    ref->io_size = fs.size[0];
    return 1;
}

static int loader_present(const rb_u8 *vbr)
{
    static const rb_u8 empty[] = {0xcd, 0x18, 0xeb, 0xfe};
    rb_u16 target, i;
    if (vbr[0] == 0xeb) {
        if (vbr[1] >= 128) { return 0; }
        target = 2 + vbr[1];
    } else {
        rb_u16 displacement = word(vbr + 1);
        if (displacement > 506) { return 0; }
        target = 3 + displacement;
    }
#ifdef RB_INSTALLED_FAT16
    if (target < 62 ||
#else
    if (target < 90 ||
#endif
            target > 506 || equal(vbr + target, empty, sizeof(empty))) { return 0; }
    for (i = target; i < 510; ++i) { if (vbr[i]) { return 1; } }
    return 0;
}

#ifndef RB_INSTALLED_FAT16
#ifdef RB_THREE_MENU
static const char *installed_fat32(rb_install_snapshot *s, rb_handoff_buffer *boot,
                               rb_installed_reference *ref, rb_sector_reader read, int installed_p3)
#else
const char *rb_installed_fat(rb_install_snapshot *s, rb_handoff_buffer *boot,
                            rb_installed_reference *ref, rb_sector_reader read)
#endif
{
    static const rb_u8 offsets[] = {0, 1, 2, 6, 7, 8};
    rb_partition p;
    rb_volume_probe probe;
    rb_u8 *vbr = boot->sector;
    rb_u16 i;
    fs.disk = s; fs.read = read; fs.cached = RB_INSTALL_NO_LBA;
    clear((rb_u8 *)fs.first, sizeof(fs.first));
    p.type = boot->entry[4]; p.start = s->start; p.sectors = s->end - s->start + 1;
    if (read(s->start, vbr, s)) { return RB_RS_FP_IO; }
#ifdef RB_THREE_MENU
    if (installed_p3) {
        /* Native Setup can choose its own serial, FAT sizes and cluster count.
           rb_probe_volume bounds every derived extent to the selected primary. */
        if (rb_probe_volume(&probe, &p, staged_read, vbr, s->disk.capacity_low, s->disk.capacity_high)
                || probe.fat_bits != 32 || probe.fats != 2 || word(vbr + 14) < 9
                || word(vbr + 24) != s->geometry[2] || word(vbr + 26) != s->geometry[1]
                || word(vbr + 40) != 0 || word(vbr + 48) != 1 || word(vbr + 50) != 6
                || vbr[66] != 0x29 || !loader_present(vbr)) { return RB_RS_TM_VOLUME; }
        s->fat.clusters = probe.clusters;
        s->fat.spc = vbr[13];
        s->fat.fat1 = p.start + word(vbr + 14);
        s->fat.fat2 = s->fat.fat1 + probe.fat_sectors;
        s->fat.data = probe.data_lba;
    } else
#endif
    if (rb_probe_volume(&probe, &p, staged_read, vbr, s->disk.capacity_low, s->disk.capacity_high)
            || probe.fat_bits != 32 || probe.fats != 2 || probe.clusters != s->fat.clusters
            || probe.total_sectors != p.sectors || probe.fat_sectors != s->fat.sectors_per_fat
            || probe.data_lba != s->fat.data || vbr[13] != s->fat.spc || word(vbr + 14) != s->fat.reserved
            || word(vbr + 24) != s->geometry[2] || word(vbr + 26) != s->geometry[1]
            || word(vbr + 40) != 0 || word(vbr + 48) != 1 || word(vbr + 50) != 6
            || vbr[66] != 0x29 || dword(vbr + 67) != (rb_install_disk_id ^ s->start)
            || !loader_present(vbr)) { return VOLUME_ERROR; }
#ifdef RB_SETUP_RESTART
    if (vbr[21] != 0xf8 || vbr[64] != 0x80 || dword(vbr + 44) != 2) {
        return RB_RS_WZ_RESTART_VOLUME;
    }
    if (read(s->fat.fat1, fs.fat[0], s) || read(s->fat.fat2, fs.fat[1], s)) { return RB_RS_FP_IO; }
    for (i = 0; i < 2; ++i) {
        if ((dword(fs.fat[i]) & 0x0fffffffUL) != 0x0ffffff8UL
                || (dword(fs.fat[i] + 4) & 0x03ffffffUL) != 0x03ffffffUL) {
            return RB_RS_WZ_RESTART_FILES;
        }
    }
    fs.cached = 0;
#endif
#ifdef RB_THREE_MENU
    if (installed_p3) {
        /* Mask the FAT32 status byte in the fingerprint, retaining the exact
           sector from disk for the real-mode handoff. */
        rb_copy_bytes(fs.sector, vbr, 512);
        fs.sector[65] = 0;
        rb_fingerprint_sector(ref->digest, s->start, fs.sector);
    } else
#endif
    { rb_fingerprint_sector(ref->digest, s->start, vbr); }
    for (i = 1; i < sizeof(offsets); ++i) {
        rb_u32 lba = s->start + offsets[i];
        if (read(lba, fs.sector, s)) { return RB_RS_FP_IO; }
#ifdef RB_SETUP_RESTART
        if (offsets[i] == 6 && !equal(vbr, fs.sector, 512)) { return RB_RS_WZ_RESTART_VOLUME; }
        if (offsets[i] == 2 || offsets[i] == 8) { rb_fingerprint_sector(ref->trial, lba, fs.sector); }
#endif
        if (offsets[i] == 1 || offsets[i] == 7) {
            if (dword(fs.sector) != 0x41615252UL || dword(fs.sector + 484) != 0x61417272UL
                    || dword(fs.sector + 508) != 0xaa550000UL) {
#ifdef RB_THREE_MENU
                if (installed_p3) {
                    /* A native format may leave the backup FSInfo sector empty. */
                    rb_u16 n;
                    if (offsets[i] != 7) { return RB_RS_TM_VOLUME; }
                    for (n = 0; n < 512; ++n) { if (fs.sector[n]) { return RB_RS_TM_VOLUME; } }
                } else
#endif
                { return VOLUME_ERROR; }
            }
            /* Windows updates the free-cluster count and next-free hint during normal use. */
            clear(fs.sector + 488, 8);
        }
#ifdef RB_THREE_MENU
        if (installed_p3 && offsets[i] == 6) { fs.sector[65] = 0; }
#endif
        rb_fingerprint_sector(ref->digest, lba, fs.sector);
    }
    if (!system_files(dword(vbr + 44), ref)) {
#ifdef RB_THREE_MENU
        if (installed_p3) { return RB_RS_TM_FILES; }
#endif
        return FILES_ERROR;
    }
    s->error_lba = RB_INSTALL_NO_LBA;
    return 0;
}
#ifdef RB_THREE_MENU
const char *rb_installed_fat(rb_install_snapshot *s, rb_handoff_buffer *boot,
                            rb_installed_reference *ref, rb_sector_reader read)
{
    return installed_fat32(s, boot, ref, read, 0);
}

const char *rb_installed_win98(rb_install_snapshot *s, rb_handoff_buffer *boot,
                              rb_installed_reference *ref, rb_sector_reader read)
{
    return installed_fat32(s, boot, ref, read, 1);
}
#endif
#else
/* DOS may stamp its own FAT16 layout and serial during original-media setup.
   Parse the BPB before following any bounded root or FAT chain. */
const char *rb_installed_fat16(rb_install_snapshot *s, rb_handoff_buffer *boot,
                              rb_installed_reference *ref, rb_sector_reader read)
{
    rb_volume_probe probe;
    rb_partition p;
    rb_u8 *vbr = boot->sector;
    fs.disk = s; fs.read = read; fs.cached = RB_INSTALL_NO_LBA;
    clear((rb_u8 *)fs.first, sizeof(fs.first));
    p.type = 6; p.start = s->start; p.sectors = s->end - s->start + 1;
    if (read(p.start, vbr, s)) { return RB_RS_FP_IO; }
    if (rb_probe_volume(&probe, &p, staged_read, vbr, s->disk.capacity_low, s->disk.capacity_high)
            || probe.fat_bits != 16 || probe.fats != 2 || probe.total_sectors != p.sectors
            || word(vbr + 24) != s->geometry[2] || word(vbr + 26) != s->geometry[1]
            || word(vbr + 17) % 16 || !loader_present(vbr)) { return VOLUME_ERROR; }
#ifdef RB_SETUP_RESTART
    if (probe.clusters != s->fat.clusters || probe.fat_sectors != s->fat.sectors_per_fat
            || probe.data_lba != s->fat.data || vbr[13] != s->fat.spc || word(vbr + 14) != s->fat.reserved
            || vbr[21] != 0xf8 || vbr[36] != 0x80 || vbr[38] != 0x29
            || !dword(vbr + 39) || (ref->serial && dword(vbr + 39) != ref->serial)) { return VOLUME_ERROR; }
    ref->serial = dword(vbr + 39);
#endif
    s->fat.bits = 16;
    s->fat.spc = vbr[13];
    s->fat.clusters = probe.clusters;
    s->fat.fat1 = p.start + word(vbr + 14);
    s->fat.fat2 = s->fat.fat1 + probe.fat_sectors;
    s->fat.root = s->fat.fat2 + probe.fat_sectors;
    s->fat.data = probe.data_lba;
    if (read(s->fat.fat1, fs.fat[0], s) || read(s->fat.fat2, fs.fat[1], s)) { return RB_RS_FP_IO; }
    if (!equal(fs.fat[0], fs.fat[1], 4) || word(fs.fat[0]) != 0xfff8U
            || (word(fs.fat[0] + 2) & 0x3fffU) != 0x3fffU) { return FILES_ERROR; }
    fs.cached = 0;
    rb_fingerprint_sector(ref->digest, p.start, vbr);
    return system_files(0, ref) ? 0 : FILES_ERROR;
}
#endif
