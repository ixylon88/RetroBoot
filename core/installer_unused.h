/* The CD deployment and switch programs share the source policy.
   Each build generates its own zero-only L2 ranges. */
rb_u16 __cdecl rb_pair_zero_span(rb_u32 first, rb_u16 count, rb_u16 drive);

static int empty(const rb_u8 *sector, rb_u16 size)
{
    while (size && !sector[size - 1]) { --size; }
    return !size;
}

/* Unprogrammed reference and the two owned QEMU fixtures. */
static int fixture_code(const rb_u8 *sector)
{
    return empty(sector, 440) || equal(sector, native_code, 440)
        || (sector[0] == 0xf4 && sector[1] == 0xeb && sector[2] == 0xfd && empty(sector + 3, 437));
}

static const char *unused(void)
{
    rb_u32 left;
    rb_u16 i, n, result;
    for (i = 0; i < sizeof(gaps) / sizeof(gaps[0]); ++i) {
        plan.error_lba = gaps[i].first;
        left = gaps[i].count;
        while (left) {
            n = left > 32 ? 32 : (rb_u16)left;
            result = rb_pair_zero_span(plan.error_lba, n, 0x80);
            if (result > n) { return RB_RS_FP_IO; }
            if (result) { plan.error_lba += result - 1; return RB_RS_WZ_HD_USED; }
            plan.error_lba += n;
            left -= n;
        }
    }
    return 0;
}
