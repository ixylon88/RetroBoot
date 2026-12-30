/* Included by the three independently linked wizard programs. The allocator
   lives in the same sector as the selection, including its retired IDs. */
#ifndef RB_INSTALLER_IDENTITY_H
#define RB_INSTALLER_IDENTITY_H

enum { LEGACY = 2, CURRENT = 3, LAST_ID = 256, ID = 44, REVISION = 52, PROFILE = 56 };
#define CHOICES (sizeof(choices) / sizeof(choices[0]))

static rb_u16 stride(const rb_u8 *cfg)
{
    return cfg[8] == LEGACY ? 52 : 64;
}

static const rb_u8 *profile_code(const rb_u8 *cfg, const rb_u8 *entry)
{
    return entry + (cfg[8] == LEGACY ? ID : PROFILE);
}

static int greater(const rb_u8 *a, const rb_u8 *b)
{
    rb_u16 n = 8;
    while (n) {
        --n;
        if (a[n] != b[n]) { return a[n] > b[n]; }
    }
    return 0;
}

static void choice_fields(rb_u8 *out, rb_u16 item, rb_u16 code_offset)
{
    const rb_u8 *name = name_code[choices[item].os];
    rb_copy_bytes(out, slot_data[choices[item].slot].prefix, 18);
    rb_copy_bytes(out + 18, name, 26);
    rb_copy_bytes(out + code_offset, name + 26, 2);
}

#ifndef RB_APPROVED_ONLY
/* Little-endian arithmetic, including the carry across the 32-bit boundary.
   Both counters stop at their maximum. Zero is never issued. */
static int increment(rb_u8 *p, rb_u16 width)
{
    while (width--) {
        if (++*p) { return 1; }
        ++p;
    }
    return 0;
}

static void watermark(rb_u8 *last, const rb_u8 *previous)
{
    rb_u16 i;
    const rb_u8 *id;
    if (previous[8] == CURRENT) {
        rb_copy_bytes(last, previous + LAST_ID, 8);
    } else {
        /* Legacy generations increased strictly. All retired IDs predate
           every entry of the last nonempty v2 draft. */
        for (i = 0; i < previous[36]; ++i) {
            id = previous + 64 + i * 52 + ID;
            if (greater(id, last)) { rb_copy_bytes(last, id, 8); }
        }
    }
}

/* Only uncommitted drafts on empty partitions are editable. A saved slot
   continues the previous selection. Moving an installed system would need
   an explicit operation, never an inference from names or similar sectors. */
static int assign_identity(rb_u8 *out, rb_u8 *last, const rb_u8 *previous)
{
    const rb_u8 *old = previous + 64;
    rb_u16 n = previous[36];
    out[REVISION] = 1;
    while (n--) {
        if (old[12] == out[12]) {
            rb_copy_bytes(out + ID, old + ID, 8);
            if (previous[8] == CURRENT) { rb_copy_bytes(out + REVISION, old + REVISION, 4); }
            return equal(out + PROFILE, profile_code(previous, old), 2)
                || increment(out + REVISION, 4);
        }
        old += stride(previous);
    }
    if (!increment(last, 8)) { return 0; }
    rb_copy_bytes(out + ID, last, 8);
    return 1;
}

static int next_draft(rb_u8 *out, const rb_u8 *previous, const rb_u16 *items, rb_u16 count)
{
    rb_u16 i;
    rb_u8 *entry;
    rb_copy_bytes(out, blank, 512);
    out[8] = CURRENT;
    rb_copy_bytes(out + 16, previous + 16, 4);
    if (!increment(out + 16, 4)) { return 0; }
    out[36] = (rb_u8)count;
    watermark(out + LAST_ID, previous);
    for (i = 0; i < count; ++i) {
        entry = out + 64 + i * 64;
        choice_fields(entry, items[i], PROFILE);
        if (!assign_identity(entry, out + LAST_ID, previous)) { return 0; }
    }
    seal(out);
    return 1;
}
#endif

/* Rebuild every byte, including the bound medium, live layout, immutable
   names, installation targets, unused space and seal. Check the transition
   from the preceding generation separately when both drafts survive. */
static int canonical(const rb_u8 *record, rb_u16 file, rb_u16 *items)
{
    static const rb_u8 zero[8] = {0};
    rb_u8 expected[512], *out;
    const rb_u8 *in, *code;
    rb_u16 count = record[36], i, j, seen = 0;
    rb_u32 gen = generation(record);
    if (gen == 1) { return equal(record, blank, 512); }
    if (!gen || !count || count > RB_SETUP_SLOTS || (gen & 1) == file
            || (record[8] != LEGACY && record[8] != CURRENT)) { return 0; }
    rb_copy_bytes(expected, blank, 512);
    expected[8] = record[8];
    rb_copy_bytes(expected + 16, record + 16, 4);
    expected[36] = (rb_u8)count;
    if (record[8] == CURRENT) { rb_copy_bytes(expected + LAST_ID, record + LAST_ID, 8); }
    for (i = 0; i < count; ++i) {
        in = record + 64 + stride(record) * i;
        out = expected + 64 + stride(record) * i;
        code = profile_code(record, in);
        for (j = 0; j < CHOICES; ++j) {
            if (in[12] == choices[j].slot + 1 && equal(code, name_code[choices[j].os] + 26, 2)) { break; }
        }
        if (j == CHOICES || (seen & (1U << choices[j].slot))) { return 0; }
        seen |= 1U << choices[j].slot;
        items[i] = j;
        if (record[8] == LEGACY) {
            choice_fields(out, j, ID);
            out[46] = in[12];
            rb_copy_bytes(out + 48, record + 16, 4);
        } else {
            choice_fields(out, j, PROFILE);
            if (equal(in + ID, zero, 8) || equal(in + REVISION, zero, 4)
                    || greater(in + ID, record + LAST_ID)) { return 0; }
            for (j = 0; j < i; ++j) {
                if (equal(in + ID, record + 64 + j * 64 + ID, 8)) { return 0; }
            }
            rb_copy_bytes(out + ID, in + ID, 12);
        }
    }
    seal(expected);
    return equal(record, expected, 512);
}

#endif
