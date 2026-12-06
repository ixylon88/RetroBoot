"""Exercise external Stage 1 recovery on the installed shared-menu fixture."""
from build_hdd import SECTOR
from install_reference import TARGET_SERIALS
from shared_menu_loader import NEW_CLUSTER
from test_dual_hdd import DATA, SAVED, SPC
from test_install_media import boot
from test_install_plan import TABLES
from test_install_target import sector_change
from test_installed_mbr import exchange
from test_osr2_hdd import sector, store, writes
from test_three_hdd import BACKUP


def qualify(qemu, bios, work, disk, views, floppy, rescue, ui, lang):
    end, blocked = 'RB T15 END', 'RB T15 BLOCKED'
    passed, intact = ['RB T15 PASS', end], ['RB T15 INTACT', end]
    yes = 'j' if lang == 'de' else 'y'

    def run(name, expected, answer=None, addresses=(), *, medium=rescue, at_confirm=None, **opts):
        request, confirm = ui['DU_REQUEST'], ui['SM_REPAIR_CONFIRM']
        keys = [(request, 'ret')]
        if answer:
            keys.append((confirm, answer))

        def exchange_at_prompt(q, prompt):
            if prompt == request:
                exchange(q, medium, False)
            elif at_confirm:
                at_confirm(q)

        boot(qemu, bios, work, 'T15 ' + name, disk, floppy, expected, keys=keys,
             before_key=exchange_at_prompt, serial=opts.pop('serial', TARGET_SERIALS[0]),
             hdd_sectors=len(addresses), **opts)
        writes(work, list(addresses))

    original_rescue = rescue.read_bytes()
    native_codes = [sector(disk, lba)[:440] for lba in (SAVED, BACKUP)]
    for index, view in enumerate(views, 1):
        for native in native_codes:
            damaged = native + view[440:]
            if damaged == view:
                raise ValueError('Fixture needs a distinct native bootstrap')
            store(disk, 0, damaged)
            run(f'P{index} cancel', [end], 'esc')
            if sector(disk, 0) != damaged:
                raise ValueError('Cancellation changed the live MBR')
            run(f'P{index} approved repair', passed, yes, [0])
            if sector(disk, 0) != view:
                raise ValueError('Repair changed the disk ID, partition table or signature')
        run(f'P{index} already intact', intact)

    # An old external P2 MBR must never replace the current P3 partition table.
    expected = views[2]
    damaged = native_codes[0] + expected[440:]
    store(disk, 0, expected[:73] + damaged[73:])
    run('resume torn boot code', passed, yes, [0])
    if sector(disk, 0) != expected:
        raise ValueError('Incomplete T15 recovery')
    store(disk, 0, damaged)
    run('foreign ATA serial', [blocked], serial=TARGET_SERIALS[1])
    run('unrelated external medium', [blocked], medium=floppy)
    run('rescue exchanged at confirmation', [blocked], yes, at_confirm=lambda q: exchange(q, floppy, False))

    with sector_change(disk, 0, 443, bytes([damaged[443] ^ 1])) as change:
        run('live MBR changed after review', [blocked], yes, at_confirm=lambda q: change())
    stage_sector = DATA + (NEW_CLUSTER - 2) * SPC + 1
    with sector_change(disk, stage_sector, 35, bytes([sector(disk, stage_sector)[35] ^ 1])) as change:
        run('installed stage changed after review', [blocked], yes, at_confirm=lambda q: change())

    for name, lba, pos, data in (
            ('unrecognized bootstrap', 0, 22, bytes([damaged[22] ^ 0xff])),
            ('different protected tail', 0, 445, bytes([damaged[445] ^ 0xff])),
            ('changed active flags', 0, 446, b'\x80'),
            ('changed EBR', TABLES[1], 12, b'!'),
            ('uncommitted shared view', TABLES[3], 450, b'\x1b'),
            ('primary GPT header', 1, 0, b'EFI PART'),
            ('backup GPT header', disk.stat().st_size // SECTOR - 1, 0, b'EFI PART'),
            ('damaged P3 enrollment', BACKUP + 1, 508, bytes([sector(disk, BACKUP + 1)[508] ^ 1]))):
        with sector_change(disk, lba, pos, data) as change:
            change()
            run(name, [blocked])
    if sector(disk, 0) != damaged or rescue.read_bytes() != original_rescue:
        raise ValueError('Refusal changed the MBR or external evidence')
    run('final P3 repair', passed, yes, [0])
