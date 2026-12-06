/* External read-only diagnosis. No HDD bootstrap or OS code is executed. */
#include "rescue.h"
#include "config.h"
#include "mbr_compare.h"
#include "mbr_console.h"
#include "backup_format.h"
#include "rescue_text.h"

enum { STAGE, CFG_A, CFG_B, FILES };
enum { OK, MISSING, IO, DIRECTORY, FAT_HEADER, CHAIN, HEADER, CRC, SHARED };
enum { MAX_CHAIN = 96 }; /* 48 KiB at the minimum 512 bytes per cluster. */

typedef struct { rb_u16 first, status; rb_u32 bytes; } file_entry;
typedef struct { rb_u16 cluster[MAX_CHAIN], count, status; } stage_path;
static const char * const names[FILES] = {"RBSTG2  BIN", "RBCFG   A  ", "RBCFG   B  "};
static const char * const reasons[] = {RB_RS_T16_OK, RB_RS_T16_MISSING, RB_RS_T16_IO,
    RB_RS_T16_DIRECTORY, RB_RS_T16_FAT_HEADER, RB_RS_T16_CHAIN, RB_RS_T16_HEADER,
    RB_RS_T16_CRC, RB_RS_T16_SHARED};
static rb_partition_scan scan;
static rb_partition *admin;
static rb_volume_probe volume;
static file_entry files[FILES];
static stage_path paths[2];
static rb_u8 mbr[512], bpb[512], block[2][512], records[2][512];
static rb_u16 root_clusters[512], root_used, fat_status[2], cfg_status[2], cfg_routes[2], shared_cfg[2];
static rb_u32 fat, root, first_difference;
static rb_u16 different, incomplete;
static rb_config_result selected;

static rb_u16 word(const rb_u8 *p) { return p[0] | ((rb_u16)p[1] << 8); }
static rb_u32 dword(const rb_u8 *p) { return word(p) | ((rb_u32)word(p + 2) << 16); }
static rb_u16 read_sector(rb_u32 lba, rb_u8 *out) { return rb_disk_read(lba, out, (void *)0); }
static int valid_cluster(rb_u16 c) { return c >= 2 && c < 0xFFF0U && c <= volume.clusters + 1; }
static rb_u32 data_lba(rb_u16 c) { return volume.data_lba + (rb_u32)(c - 2) * bpb[13]; }

static rb_u16 __cdecl captured_bpb(rb_u32 lba, rb_u8 *out, void *opaque)
{
    (void)opaque;
    if (lba != admin->start) { return 1; }
    rb_copy_bytes(out, bpb, 512);
    return 0;
}

static const char *mount(void)
{
    rb_rescue_device device;
    rb_u16 i;
    rb_u32 start;
    if (rb_rescue_probe(&device) || read_sector(0, mbr)) { return RB_RS_T16_DISK; }
    if (!equal(mbr + 432, (const rb_u8 *)"RBM1", 4)) { return RB_RS_T16_ADMIN; }
    if (rb_scan_partitions(&scan, rb_disk_read, (void *)0, device.capacity_low,
                           device.capacity_high, dword(mbr + 440))) { return RB_RS_T16_LAYOUT; }
    start = dword(mbr + 436);
    for (i = 4; i < scan.count; ++i) {
        rb_partition *p = &scan.entries[i];
        if (p->logical && p->start == start && (p->type == 0x16 || p->type == 0x1E)) { admin = p; break; }
    }
    if (!admin) { return RB_RS_T16_ADMIN; }
    if (read_sector(start, bpb) || rb_probe_volume(&volume, admin, captured_bpb, (void *)0,
            device.capacity_low, device.capacity_high) || volume.fat_bits != 16 || volume.fats != 2
            || volume.total_sectors != admin->sectors || word(bpb + 14) != 1 || word(bpb + 17) != 512) {
        return RB_RS_T16_BPB;
    }
    fat = start + 1;
    root = fat + 2 * volume.fat_sectors;
    return root + 32 == volume.data_lba ? (const char *)0 : RB_RS_T16_BPB;
}

static int read_directory(void)
{
    rb_u16 i, j, k, end = 0;
    for (k = 0; k < FILES; ++k) { files[k].status = MISSING; }
    for (i = 0; i < 32 && !end; ++i) {
        if (read_sector(root + i, block[0])) { return 0; }
        for (j = 0; j < 512; j += 32) {
            const rb_u8 *e = block[0] + j;
            rb_u16 c = word(e + 26);
            if (!e[0]) { end = 1; break; }
            if (e[0] == 0xE5 || e[11] == 0x0F || (e[11] & 8)) { continue; }
            if (valid_cluster(c)) { root_clusters[root_used++] = c; }
            for (k = 0; k < FILES; ++k) {
                file_entry *f = &files[k];
                if (!equal(e, (const rb_u8 *)names[k], 11)) { continue; }
                if (f->status != MISSING || (e[11] & 0xD0) || word(e + 20) || !valid_cluster(c)) {
                    f->status = DIRECTORY;
                } else {
                    f->first = c; f->bytes = dword(e + 28);
                    f->status = (k == STAGE ? f->bytes < 33 || f->bytes > 0xC000UL : f->bytes != 512)
                        ? DIRECTORY : OK;
                }
            }
        }
    }
    for (k = 0; k < FILES; ++k) {
        rb_u16 owners = 0;
        if (files[k].status != OK) { continue; }
        for (i = 0; i < root_used; ++i) { if (root_clusters[i] == files[k].first) { ++owners; } }
        if (owners != 1) { files[k].status = SHARED; }
    }
    return 1;
}

static void compare_fats(void)
{
    rb_u16 i, j, status[2];
    for (i = 0; i < volume.fat_sectors; ++i) {
        for (j = 0; j < 2; ++j) {
            status[j] = read_sector(fat + j * volume.fat_sectors + i, block[j]);
            if (status[j]) { incomplete = 1; }
            if (!i) {
                fat_status[j] = status[j] ? IO :
                    (word(block[j]) != (0xFF00U | bpb[21]) || (word(block[j] + 2) & 0x3FFFU) != 0x3FFFU)
                    ? FAT_HEADER : OK;
            }
        }
        if (!status[0] && !status[1] && !different && !equal(block[0], block[1], 512)) {
            different = 1; first_difference = fat + i;
        }
    }
}

static rb_u16 successor(rb_u16 mirror, rb_u16 c, rb_u16 *next)
{
    if (fat_status[mirror]) { return fat_status[mirror]; }
    if (read_sector(fat + mirror * volume.fat_sectors + c / 256, block[0])) { return IO; }
    *next = word(block[0] + (c % 256) * 2);
    return OK;
}

/* Match the RBS2 contract of boot/bootstrap.asm, including the BSS/stack bounds. */
static int stage_header(const rb_u8 *p, rb_u32 bytes)
{
    return equal(p, (const rb_u8 *)"\xEB\x1ERBS2", 6) && word(p + 6) == 32 && dword(p + 8) == bytes
        && word(p + 16) == 0x1000 && word(p + 18) == 32 && word(p + 20) == 2
        && word(p + 22) >= bytes && word(p + 24) > word(p + 22) && word(p + 24) <= 0xE000U
        && word(p + 26) == 0xE000U && word(p + 28) == 0xFFFEU && !word(p + 30);
}

/* Resolve allocation before reading code so a bad payload cannot conceal an
   observed cross-link into a configuration record on the same mirror. */
static rb_u16 stage_chain(rb_u16 mirror)
{
    const file_entry *f = &files[STAGE];
    stage_path *path = &paths[mirror];
    rb_u16 c = f->first, next, i, status, needed;
    if (f->status) { return f->status; }
    needed = (rb_u16)((f->bytes + volume.cluster_bytes - 1) / volume.cluster_bytes);
    if (needed > MAX_CHAIN) { return CHAIN; }
    while (path->count < needed) {
        if (!valid_cluster(c)) { return CHAIN; }
        for (i = 0; i < path->count; ++i) { if (c == path->cluster[i]) { return CHAIN; } }
        if (path->count) {
            for (i = 0; i < 2; ++i) {
                if (c == files[CFG_A + i].first) { shared_cfg[i] |= 1U << mirror; }
            }
            for (i = 0; i < root_used; ++i) { if (c == root_clusters[i]) { return SHARED; } }
        }
        path->cluster[path->count++] = c;
        status = successor(mirror, c, &next);
        if (status) { return status; }
        c = next;
    }
    return c >= 0xFFF8U ? OK : CHAIN;
}

static rb_u16 check_stage(rb_u16 mirror)
{
    const stage_path *path = &paths[mirror];
    rb_u32 left = files[STAGE].bytes, crc = 0xFFFFFFFFUL, expected = 0;
    rb_u16 i, sector, n, skip, status = stage_chain(mirror);
    if (status) { return status; }
    for (i = 0; i < path->count; ++i) {
        for (sector = 0; sector < bpb[13] && left; ++sector) {
            if (read_sector(data_lba(path->cluster[i]) + sector, block[0])) { return IO; }
            skip = 0;
            if (!i && !sector) {
                if (!stage_header(block[0], left)) { return HEADER; }
                expected = dword(block[0] + 12); skip = 32;
            }
            n = left < 512 ? (rb_u16)left : 512;
            crc = rb_backup_crc_update(crc, block[0] + skip, n - skip);
            left -= n;
        }
    }
    return (crc ^ 0xFFFFFFFFUL) == expected ? OK : CRC;
}

static void check_config(void)
{
    rb_u16 k, m, next, status, mask = 0;
    for (k = 0; k < 2; ++k) {
        const file_entry *f = &files[CFG_A + k];
        cfg_status[k] = f->status;
        if (f->status) { continue; }
        cfg_status[k] = CHAIN;
        for (m = 0; m < 2; ++m) {
            if (shared_cfg[k] & (1U << m)) { cfg_status[k] = SHARED; continue; }
            status = successor(m, f->first, &next);
            if (status == OK && next >= 0xFFF8U) { cfg_routes[k] |= 1U << m; }
            if (status == IO) { cfg_status[k] = IO; }
        }
        if (!cfg_routes[k]) { continue; }
        cfg_status[k] = read_sector(data_lba(f->first), records[k]) ? IO : OK;
        if (cfg_status[k] == OK) { mask |= 1U << k; }
    }
    rb_config_select(&selected, records[0], records[1], mask, &scan, admin);
}

static void report(void)
{
    static const char * const routes[] = {"-", "FAT 1", "FAT 2", "FAT 1 + 2"};
    static const char * const config_errors[] = {RB_RS_T16_OK, RB_RS_T16_MISSING, RB_RS_T16_IO,
        RB_RS_T16_FORMAT, RB_RS_T16_CRC, RB_RS_T16_ID, RB_RS_T16_PROFILE};
    rb_u16 i;
    line(incomplete ? RB_RS_T16_INCOMPLETE : different ? RB_RS_T16_DIFFER : RB_RS_T16_MATCH);
    if (different) {
        rb_u32 lba = first_difference;
        print(RB_RS_T16_DIFF_LBA); print("0x");
        for (i = 0; i < 8; ++i) { rb_putc("0123456789ABCDEF"[lba >> 28]); lba <<= 4; }
        line("");
    }
    for (i = 0; i < 2; ++i) {
        print(i ? "RBSTG2.BIN / FAT 2: " : "RBSTG2.BIN / FAT 1: "); line(reasons[paths[i].status]);
    }
    if (paths[0].status && paths[1].status) { line("RB T16 STAGE NONE"); }
    else if (paths[0].status) { line("RB T16 STAGE FAT2"); }
    else if (paths[1].status) { line("RB T16 STAGE FAT1"); }
    else if (paths[0].count == paths[1].count && equal((const rb_u8 *)paths[0].cluster,
            (const rb_u8 *)paths[1].cluster, paths[0].count * sizeof(rb_u16))) { line("RB T16 STAGE BOTH"); }
    else { line(RB_RS_T16_AMBIGUOUS); line("RB T16 STAGE AMBIGUOUS"); }
    for (i = 0; i < 2; ++i) {
        print(i ? "RBCFG.B: " : "RBCFG.A: ");
        print(cfg_status[i] ? reasons[cfg_status[i]] : config_errors[selected.copies[i]]);
        print("  ["); print(routes[cfg_routes[i]]); line("]");
    }
    if (selected.source != RB_CONFIG_NONE) {
        count(RB_RS_T16_GENERATION, selected.config.generation);
        line(selected.source ? "RB T16 CFG B" : "RB T16 CFG A");
    } else if (selected.status == RB_CONFIG_CONFLICT) {
        line(RB_RS_T16_CONFLICT); line("RB T16 CFG CONFLICT");
    } else { line("RB T16 CFG NONE"); }
}

rb_u16 __cdecl rb_t16_run(rb_u16 boot)
{
    const char *error;
    rb_u16 i;
    (void)boot;
    line(RB_RS_T16_TITLE);
    error = mount();
    if (!error && !read_directory()) { error = RB_RS_T16_ROOT_IO; }
    if (!error) {
        compare_fats();
        for (i = 0; i < 2; ++i) { paths[i].status = check_stage(i); }
        check_config();
        if (read_sector(0, block[0]) || !equal(mbr, block[0], 512)
                || read_sector(admin->start, block[0]) || !equal(bpb, block[0], 512)) { error = RB_RS_T16_CHANGED; }
    }
    if (error) { line(error); return 1; }
    report();
    return 0;
}
