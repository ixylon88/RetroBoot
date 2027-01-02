"""Build an independent, read-only FAT12 diagnostic floppy, never install it."""
import argparse
import json
import os
import re
import struct
import subprocess
import sys
import zlib

try:
    from .installer_layout import DEFAULT_LAYOUT
    from .installer_profiles import catalog_id, load_profiles, render_profiles
    from .installer_draft import write_reference as write_draft_reference
    from .installer_hdd import (FAT3_SOURCE, PAIR_SOURCE, RUN3_SOURCE, SOURCE as HDD_SOURCE,
                                RESCAN_SOURCE, THIRD_SOURCE, TRIO_RELEASE, TRIO_SOURCE)
    from .osr2_loader import build_osr2
    from .install_reference import control_template, reference_header, write_visibility_reference
    from .prepare_mbr_target import WITNESS_CLUSTER, allocate_profile
    from .build_inputs import source_hashes, check_build_inputs
    from .mbr_restart_fixtures import carrier_images, witness_floppy, original_media, RESERVATION_CARRIER, RESERVATION_WITNESS
    from .build_abi_probe import inspect_map, prepare_output
    from .build_hdd import inspect_stage2, layout, write_fixture
    from .rescue_text import LANGUAGES, load_catalog, metadata, output_name, render_header
    from .setup_toolchain import LOCK, ROOT, TOOLCHAIN, sha256, verify
    from .backup_vectors import model_header, cases as backup_cases, sources as backup_sources
    from .backup_encode_vectors import model_header as encode_header, cases as encode_cases, assertions as encode_assertions
    from .backup_stream_vectors import model_header as stream_header, cases as stream_cases, assertions as stream_assertions
    from .backup_verify_vectors import model_header as verify_header
    from .backup_live_vectors import model_header as live_header, cases as live_cases, assertions as live_assertions, expected_reads as live_reads
    from .rescue_file_fixtures import make_fixture as file_fixture, specifications as file_specs, file_chain, put_backup
    from .backup_boot_vectors import model_header as boot_header, cases as boot_cases, fixture as boot_fixture
    from .backup_record_vectors import model_header as record_header, cases as record_cases, fixture as record_fixture
    from .journal_records import io_model_header
    from .backup_target_vectors import ASSERTIONS as TARGET_ASSERTIONS, expected_reads as target_reads
    from .backup_plan_vectors import model_header as plan_header, assertions as plan_assertions, expected_reads as plan_reads, cases as plan_cases
    from .backup_payload_vectors import model_header as payload_header, assertions as payload_assertions, expected_reads as payload_reads, cases as payload_cases
    from .rescue_match_fixtures import disk as match_disk, floppy as match_floppy, specs as match_specs, backup as match_backup, resealed_original
    from .rescue_plan_fixtures import disk as plan_disk, specs as plan_specs, stream_reference
except ImportError:
    from installer_layout import DEFAULT_LAYOUT
    from installer_profiles import catalog_id, load_profiles, render_profiles
    from installer_draft import write_reference as write_draft_reference
    from installer_hdd import (FAT3_SOURCE, PAIR_SOURCE, RUN3_SOURCE, SOURCE as HDD_SOURCE,
                                RESCAN_SOURCE, THIRD_SOURCE, TRIO_RELEASE, TRIO_SOURCE)
    from osr2_loader import build_osr2
    from install_reference import control_template, reference_header, write_visibility_reference
    from prepare_mbr_target import WITNESS_CLUSTER, allocate_profile
    from build_inputs import source_hashes, check_build_inputs
    from mbr_restart_fixtures import carrier_images, witness_floppy, original_media, RESERVATION_CARRIER, RESERVATION_WITNESS
    from build_abi_probe import inspect_map, prepare_output
    from build_hdd import inspect_stage2, layout, write_fixture
    from rescue_text import LANGUAGES, load_catalog, metadata, output_name, render_header
    from setup_toolchain import LOCK, ROOT, TOOLCHAIN, sha256, verify
    from backup_vectors import model_header, cases as backup_cases, sources as backup_sources
    from backup_encode_vectors import model_header as encode_header, cases as encode_cases, assertions as encode_assertions
    from backup_stream_vectors import model_header as stream_header, cases as stream_cases, assertions as stream_assertions
    from backup_verify_vectors import model_header as verify_header
    from backup_live_vectors import model_header as live_header, cases as live_cases, assertions as live_assertions, expected_reads as live_reads
    from rescue_file_fixtures import make_fixture as file_fixture, specifications as file_specs, file_chain, put_backup
    from backup_boot_vectors import model_header as boot_header, cases as boot_cases, fixture as boot_fixture
    from backup_record_vectors import model_header as record_header, cases as record_cases, fixture as record_fixture
    from journal_records import io_model_header
    from backup_target_vectors import ASSERTIONS as TARGET_ASSERTIONS, expected_reads as target_reads
    from backup_plan_vectors import model_header as plan_header, assertions as plan_assertions, expected_reads as plan_reads, cases as plan_cases
    from backup_payload_vectors import model_header as payload_header, assertions as payload_assertions, expected_reads as payload_reads, cases as payload_cases
    from rescue_match_fixtures import disk as match_disk, floppy as match_floppy, specs as match_specs, backup as match_backup, resealed_original
    from rescue_plan_fixtures import disk as plan_disk, specs as plan_specs, stream_reference

IMAGE_BYTES = 1474560
PAYLOAD_LBA = 33
MIN_HEADROOM_BYTES = 1536
PROVENANCE_ASSERTIONS = 219
HDD_CASES = {
    'metadata-only': dict(layout=0,entries=5,ebrs=1,marker=1),
    'unknown-code': dict(layout=0,entries=5,ebrs=1,marker=0),
    'erased-mbr': dict(layout=2,signature=0,marker=0,disk_id=0),
    'bad-signature': dict(layout=2,signature=0xAA00,marker=1),
    'gpt-protective': dict(layout=5,marker=1),
    'bad-ebr': dict(layout=2,error_lba=63,marker=1),
    'loop-ebr': dict(layout=12,error_lba=63,marker=1),
    'mbr-io': dict(status=4,fault_lba=0,fault_once=False),
    'mbr-retry': dict(layout=0,entries=5,ebrs=1,marker=1,fault_lba=0,fault_once=True),
    'ebr-io': dict(layout=1,error_lba=63,marker=1,fault_lba=63,fault_once=False),
}

def inspect_payload(data):
    if (not 33 <= len(data) <= 0xC000 or data[:6]!=b'\xeb\x1eRBRS'
            or struct.unpack_from('<H',data,6)[0]!=32
            or struct.unpack_from('<I',data,8)[0]!=len(data)
            or struct.unpack_from('<3H',data,16)!=(0x1000,32,1)):
        raise ValueError('Invalid rescue header or file bounds')
    begin,end,low,top,flags=struct.unpack_from('<5H',data,22)
    if not len(data)<=begin<end<=low or (low,top,flags)!=(0xE000,0xFFFE,0):raise ValueError('Invalid rescue BSS/stack')
    return dict(file_bytes=len(data),bss_begin=begin,bss_end=end,stack_low=low,stack_top=top)

def seal_payload(data):
    inspect_payload(data);result=bytearray(data)
    struct.pack_into('<I',result,12,zlib.crc32(result[32:]));return bytes(result)

def check_headroom(header):
    # Build reserve below the fixed stack guard, not additional stack space.
    remaining = header['stack_low'] - header['bss_end']
    if remaining < MIN_HEADROOM_BYTES:
        raise ValueError(f'Rescue static-memory headroom {remaining} bytes; '
                         f'at least {MIN_HEADROOM_BYTES} required')
    return remaining

def fat12_set(fat,cluster,value):
    if not 0<=cluster<2849 or not 0<=value<=0xFFF:raise ValueError('FAT12 entry outside fixture')
    at=cluster+cluster//2;pair=struct.unpack_from('<H',fat,at)[0]
    pair=(pair&0x000F)|(value<<4) if cluster&1 else (pair&0xF000)|value
    struct.pack_into('<H',fat,at,pair)

def check_seal(payload):
    inspect_payload(payload)
    if struct.unpack_from('<I',payload,12)[0]!=zlib.crc32(payload[32:]):raise ValueError('Unsealed rescue payload')

def make_image(boot,payload,*,control=None):
    check_seal(payload)
    total = 2880 - len(control[1]) if control else 2880
    if (len(boot)!=512 or boot[510:]!=b'\x55\xaa' or boot[11:36]
            !=struct.pack('<HBHBHHBHHHII',512,1,1,2,224,total,0xF0,9,18,2,0,0)):
        raise ValueError('Unsupported rescue FAT12 BPB')
    image=bytearray(IMAGE_BYTES);image[:512]=boot
    fat=bytearray(9*512);fat[:3]=b'\xf0\xff\xff';sectors=(len(payload)+511)//512
    for i in range(sectors):fat12_set(fat,i+2,0xFFF if i==sectors-1 else i+3)
    image[512:10*512]=fat;image[10*512:19*512]=fat
    root=19*512;image[root:root+11]=b'RB RESCUE  ';image[root+11]=8
    root+=32;image[root:root+11]=b'RBRESCUEBIN';image[root+11]=0x20
    for offset in (16,18,24):struct.pack_into('<H',image,root+offset,0x21) # 1980-01-01
    struct.pack_into('<HI',image,root+26,2,len(payload))
    padded=payload+b'\xa5'*(-len(payload)%512)
    image[PAYLOAD_LBA*512:PAYLOAD_LBA*512+len(padded)]=padded
    if control:
        bpb, records = control
        if boot[3:36] != bpb or any(image[total * 512:]) or any(len(r) != 512 for r in records):
            raise ValueError('Invalid handoff control floppy')
        image[total * 512:] = b''.join(records)
    return bytes(image)


def build_programs(destination, language, nasm, run, *, installer):
    """Keep independently sealed programs contiguous on one paired FAT12 medium."""
    if installer:
        name, primary, key = 'installer', 'retroboot-rescue', 'WZ_BOOT_MENU'
        extras = [('installer', b'RBSETUP BIN', 'SECOND'), ('setup-restart', b'RBRESUMEBIN', 'RESTART'),
                  ('setup-hdd', b'RBHDD   BIN', 'HDD'), ('setup-switch', b'RBNEXT  BIN', 'SWITCH'),
                  ('setup-target', b'RBFAT2  BIN', 'TARGET'), ('setup-follow', b'RBFOLLOWBIN', 'FOLLOW'),
                  ('setup-pair', b'RBPAIR  BIN', 'PAIR'), ('setup-third', b'RBTHIRD BIN', 'THIRD'),
                  ('setup-fat3', b'RBFAT3  BIN', 'FAT3'), ('setup-run3', b'RBRUN3  BIN', 'RUN3'),
                  ('setup-trio', b'RBTRIO  BIN', 'TRIO'), ('setup-rescan', b'RBSCAN  BIN', 'RESCAN')]
    else:
        name, primary, key = 'mbr-backup', 'mbr-target', 'PAIR_MENU'
        extras = [('backup-disk', b'RBBACKUPBIN', 'SECOND')]
    program = (destination / (primary + '.bin')).read_bytes()
    flags = []
    strings = load_catalog(language)
    loading = program
    programs = []
    if installer:
        menu = ('\r\nRetroBoot\r\n\r\n' + strings[key] + '\r\n\r\n'
                + strings['WZ_BOOT_FIRST'] + '\r\n' + strings['WZ_BOOT_SECOND'] + '\r\n'
                + strings['WZ_BOOT_THIRD'] + '\r\n\r\n' + strings['WZ_BOOT_HDD'] + '\r\n'
                + strings['WZ_BOOT_RESCUE'] + '\r\n\0').encode('cp437')
        # Load the adjacent text sector along with the sealed rescue file.
        # F8 clears this temporary area during ordinary BSS initialization.
        menu_at = (len(program) + 511) & ~511
        if len(menu) > 512 or menu_at + 512 > inspect_payload(program)['bss_end']:
            raise ValueError('Installer menu must fit one temporary BSS sector')
        programs.append((b'RBCHOICETXT', menu))
        loading = program.ljust(menu_at, b'\xa5') + menu
        flags = ['-DRB_INSTALLER_CD=1', f'-DRB_CD_MENU={menu_at}',
                 f'-DRB_THIRD_LBA={THIRD_SOURCE}', f'-DRB_FAT3_LBA={FAT3_SOURCE}', f'-DRB_RUN3_LBA={RUN3_SOURCE}',
                 f'-DRB_TRIO_LBA={TRIO_SOURCE}', f'-DRB_RESCAN_LBA={RESCAN_SOURCE}']
    else:
        flags.append('-DRB_BOOT_MENU=' + ','.join(map(str, strings[key].encode('cp437'))))
    for stem, filename, tag in extras:
        extra = (destination / (stem + '.bin')).read_bytes()
        check_seal(extra)
        flags.extend([f'-DRB_{tag}_BYTES={len(extra)}', f'-DRB_{tag}_CRC={zlib.crc32(extra)}'])
        programs.append((filename, extra))
    boot = destination / (name + '-boot.bin')
    run(nasm, '-Werror', '-f', 'bin', '-I', './', f'-DRB_RESCUE_BYTES={len(loading)}',
        f'-DRB_RESCUE_CRC={zlib.crc32(loading)}', *flags,
        'boot/rescue.asm', '-o', boot)
    image = bytearray(allocate_profile(make_image(boot.read_bytes(), program), fat12_set))
    first = 2 + (len(program) + 511) // 512
    fat = image[512:10 * 512]
    if installer:
        programs.append((b'RBL2    BIN', (destination / 'setup-release.bin').read_bytes()))
        programs.append((b'RBPAIRL2BIN', (destination / 'setup-pair-release.bin').read_bytes()))
        programs.append((b'RBTRIOL2BIN', (destination / 'setup-trio-release.bin').read_bytes()))
    sources = {b'RBSCAN  BIN': RESCAN_SOURCE, b'RBTRIO  BIN': TRIO_SOURCE, b'RBTRIOL2BIN': TRIO_RELEASE,
               b'RBL2    BIN': HDD_SOURCE, b'RBPAIRL2BIN': PAIR_SOURCE, b'RBTHIRD BIN': THIRD_SOURCE,
               b'RBFAT3  BIN': FAT3_SOURCE, b'RBRUN3  BIN': RUN3_SOURCE}
    # Pack fixed extents in LBA order, independently of the order of the menu keys.
    programs.sort(key=lambda entry: sources.get(entry[0], 0))
    for index, (filename, extra) in enumerate(programs, 4):
        if filename in sources:
            if PAYLOAD_LBA + first - 2 > sources[filename]:
                raise ValueError('Overlapping installer CD payloads')
            first = sources[filename] - PAYLOAD_LBA + 2
        end = first + (len(extra) + 511) // 512
        if end > WITNESS_CLUSTER:
            raise ValueError('Program overlaps the FAT12 witness')
        for cluster in range(first, end):
            fat12_set(fat, cluster, 0xfff if cluster + 1 == end else cluster + 1)
        entry = 19 * 512 + index * 32  # entries 2 and 3 hold the profile and witness
        image[entry:entry + 12] = filename + b'\x20'
        struct.pack_into('<HI', image, entry + 26, first, len(extra))
        start = (PAYLOAD_LBA + first - 2) * 512
        image[start:start + len(extra)] = extra
        first = end
    image[512:10 * 512] = image[10 * 512:19 * 512] = fat
    diskette = destination / (name + '.img')
    diskette.write_bytes(image)
    return boot, diskette


def hdd_fixture(name):
    if name not in HDD_CASES:raise ValueError('Unknown rescue HDD fixture')
    size,admin,extents=layout(False)
    # Deliberately no HDD boot code, VBR, bootstrap, FAT or Stage 2 contents.
    mbr=bytearray(extents[0]);mbr[432:436]=b'RBM1';ebr=bytearray(extents[63*512])
    if name=='unknown-code':mbr[:440]=b'\xcc'*440
    elif name=='erased-mbr':mbr[:]=bytes(512)
    elif name=='bad-signature':mbr[510]=0
    elif name=='gpt-protective':mbr[498]=0xEE
    elif name=='bad-ebr':ebr[510]=0
    elif name=='loop-ebr':
        ebr[466]=5;struct.pack_into('<II',ebr,470,0,128520)
    return size,{0:bytes(mbr),63*512:bytes(ebr)}

def installer_suffix(disk, user_profiles):
    return disk.suffix + ('' if user_profiles is None else '-user')


def build(kind='rescue', language='en', *, installer_disk=DEFAULT_LAYOUT, user_profiles=None):
    if kind not in ('rescue','rescue-repeat'):raise ValueError('Unsupported rescue build output')
    inputs = source_hashes(ROOT)
    profiles = load_profiles() if user_profiles is None else user_profiles
    suffix = installer_suffix(installer_disk, user_profiles)
    destination = ROOT / 'build' / (output_name(kind, language) + suffix)
    prepare_output(destination)
    lock=json.loads(LOCK.read_text());nasm=TOOLCHAIN/('nasm-'+lock['nasm']['version'])/'nasm'
    wcc,wlink=(TOOLCHAIN/'watcom'/name for name in ('wcc','wlink'))
    for name,p in (('wcc',wcc),('wlink',wlink)):verify(p,lock['open_watcom']['executables'][name])
    if subprocess.check_output([str(nasm),'-v'],text=True).split()[:3]!=['NASM','version',lock['nasm']['version']]:raise ValueError('Wrong NASM')
    env={k:v for k,v in os.environ.items() if k.upper() not in {'WCC','WLINK','WATCOM','INCLUDE','LIB','LIBPATH'}}
    def run(*args):
        r=subprocess.run([str(a) for a in args],cwd=ROOT,env=env,capture_output=True,text=True)
        if r.returncode or 'Warning!' in r.stdout+r.stderr:raise ValueError('Build failed: '+r.stdout+r.stderr)
    write_visibility_reference(destination)
    (destination/'installer_profiles.h').write_text(render_profiles(profiles), encoding='ascii')
    write_draft_reference(destination, profiles, installer_disk)
    (destination/'installer_reference.h').write_text(reference_header(installer_disk.plan()), encoding='ascii')
    (destination/'install_reference.h').write_text(reference_header(), encoding='ascii')
    (destination/'rescue_text.h').write_text(render_header(language, profiles),encoding='ascii')
    (destination/'backup_vectors.h').write_text(model_header(),encoding='ascii')
    (destination/'backup_encode_vectors.h').write_text(encode_header(),encoding='ascii')
    (destination/'backup_stream_vectors.h').write_text(stream_header(),encoding='ascii')
    (destination/'backup_verify_vectors.h').write_text(verify_header(), encoding='ascii')
    (destination/'backup_live_vectors.h').write_text(live_header(),encoding='ascii')
    (destination/'backup_record_vectors.h').write_text(record_header(),encoding='ascii')
    (destination/'backup_boot_vectors.h').write_text(boot_header(),encoding='ascii')
    (destination/'journal_io_fixture.h').write_text(io_model_header(),encoding='ascii')
    (destination/'backup_plan_vectors.h').write_text(plan_header(),encoding='ascii')
    (destination/'backup_payload_vectors.h').write_text(payload_header(),encoding='ascii')
    stage1 = destination / 'restore-stage1.bin'
    run(nasm, '-Werror', '-f', 'bin', '-I', './', 'boot/mbr.asm', '-o', stage1)
    code = stage1.read_bytes()
    if len(code) != 440 or code[432:] != b'RBM1' + bytes(4):
        raise ValueError('Unexpected MBR executable and parameter boundary')
    (destination / 'restore_stage1.h').write_text(
        'static const rb_u8 stage1_code[] = {' + ','.join(map(str, code[:432])) + '};\n')
    objects=[]
    for name,source in (('runtime','core/rescue_runtime.c'),('inspect','core/rescue_inspect.c'),('partitions','core/partitions.c'),('config','core/config.c'),('model','tests/rescue/model.c')):
        obj=destination/(name+'.obj');run(wcc,'-q','-3','-ms','-ecc','-s','-zl','-zld','-w4','-wx','-i=include','-i='+str(destination),'-fo='+str(obj),source)
        if name!='model':objects.append(obj)
    for name,source in (('rescue-ui','core/rescue.c'),('t16-ui','core/t16.c'),('rescue-plan','core/rescue_plan.c'),('rescue-file','core/rescue_file.c'),
            ('rescue-file-tests','tests/rescue/file.c'),('rescue-backup','core/rescue_backup.c'),('backup','core/backup.c'),('backup-tests','tests/backup/model.c'),
            ('backup-format','core/backup_format.c'),('backup-encode','core/backup_encode.c'),
            ('backup-encode-tests','tests/backup/encode.c'),
            ('backup-stream','core/backup_stream.c'),('backup-stream-tests','tests/backup/stream.c'),
            ('mbr-provenance','core/mbr_provenance.c'),('mbr-provenance-tests','tests/backup/provenance.c'),
            ('mbr-restart-core','core/mbr_restart.c'),('mbr-restart-tests','tests/backup/restart.c'),
            ('mbr-witness-core','core/mbr_first_witness.c'),('mbr-witness-tests','tests/backup/first_witness.c'),
            ('mbr-witness-file','core/mbr_witness_file.c'),('mbr-review-ui','core/mbr_review_ui.c'),('mbr-approval-core','core/mbr_approval.c'),('mbr-review-tests','tests/backup/review.c'),
            ('mbr-floppy','core/mbr_floppy.c'),('mbr-ata','core/mbr_ata.c'),('mbr-target-ui','core/mbr_target.c'),
            ('mbr-original-core','core/mbr_original.c'),('mbr-original-tests','tests/backup/original.c'),
            ('mbr-reservation-core','core/mbr_reservation.c'),('mbr-reservation-tests','tests/backup/reservation.c'),
            ('journal-recovery-ui','core/journal_recovery.c'),('profile-recovery-ui','core/profile_recovery.c'),
            ('journal','core/journal.c'),('dos-scope','core/dos_scope.c'),
            ('fat-plan-core','core/fat_plan.c'),('fat-plan-ui','core/fat_plan_ui.c'),('fat-plan-tests','tests/format/plan.c'),
            ('installed-boot-ui','core/installed_boot.c'),('installed-mbr-ui','core/installed_mbr.c'),
            ('installed-saved','core/installed_saved.c'),('installed-proof','core/installed_proof.c'),('installed-fat','core/installed_fat.c'),
            ('install-device','core/install_device.c'),('install-layout','core/install_layout.c'),('install-view-ui','core/install_view.c'),
            ('preview-layout','core/install_layout.c'),
            ('installer-config','core/config.c'),
            ('installer-plan','core/installer_plan.c'),('installer-ui','core/installer.c'),
            ('installer-check','core/installer_check.c'),('installer-ide','core/ide_pair.c'),
            ('installer-draft','core/installer_draft.c'),('installer-prepare','core/installer_prepare.c'),
            ('installer-layout','core/install_layout.c'),
            ('restart-ui','core/installer_restart.c'),('restart-check','core/installer_check.c'),
            ('restart-preview','core/installer_check.c'),
            ('restart-draft','core/installer_draft.c'),('restart-fat16','core/installed_fat.c'),
            ('restart-fat32','core/installed_fat.c'),
            ('install-media-ui','core/install_media.c'),('install-target-ui','core/install_media.c'),
            ('install-target-view-ui','core/install_view.c'),('install-fat32','core/install_fat32.c'),
            ('fat-image','core/fat_image.c'),
            ('ide-pair','core/ide_pair.c'),('install-plan-ui','core/install_plan.c'),('fat-review','core/fat_review.c'),('fat-format-ui','core/fat_format.c'),
            ('backup-store','core/backup_store.c'),('mbr-restore-ui','core/mbr_restore.c'),
            ('backup-disk-ui','core/backup_disk.c'),('backup-verify','core/backup_verify.c'),('backup-verify-tests','tests/backup/verify.c'),
            ('backup-live','core/backup_live.c'),('backup-live-tests','tests/backup/live.c'),
            ('backup-boot','core/backup_boot.c'),('backup-boot-tests','tests/backup/boot.c'),
            ('fat-boot','core/fat_boot.c'),('fingerprint','core/fingerprint.c'),('backup-links','core/backup_links.c'),
            ('backup-records','core/backup_records.c'),('backup-record-tests','tests/backup/records.c'),
            ('backup-target','core/backup_target.c'),('backup-target-tests','tests/backup/target.c'),
            ('backup-plan','core/backup_plan.c'),('backup-plan-tests','tests/backup/plan.c'),
            ('backup-payload-tests','tests/backup/payload.c'),
            ('target-audit','core/admin_audit.c'),
            ('saved-state','core/state.c'),('saved-record-io','core/record_io.c'),('saved-volume','core/volume.c')):
        # These modules share one 16-bit segment with the backup and journal proofs.
        size_flags = ['-os'] if name in ('backup-target','dos-scope','journal-recovery-ui','profile-recovery-ui') else []
        # Keep repeated console calls out of line in the two journal repair programs.
        if name in ('journal-recovery-ui', 'profile-recovery-ui'):
            size_flags.append('-oe=0')
        target_flags = ['-dRB_INSTALL_FORMATTED=1'] if name in ('install-target-ui','install-target-view-ui') else []
        # Keep the fixed P2 rehearsal and its released HDD recovery images
        # independent of the planner and the wizard's selectable profiles.
        if name == 'install-layout':
            target_flags = ['-dRB_REFERENCE_MENU=1']
        if name.startswith('installer-'):
            size_flags = ['-os']
            if name in ('installer-layout', 'installer-ui', 'installer-draft'):
                # Keep the 16-bit stack reserve with the expanded catalog.
                size_flags.append('-oe=0')
        if name == 'installer-config':
            target_flags = ['-dRB_LAYOUT_ONLY=1']
        if name in ('installer-layout', 'installer-ide'):
            target_flags = ['-dRB_INSTALLER_DRAFT=1']
        if name.startswith('restart-'):
            size_flags = ['-os']
            target_flags = ['-dRB_SETUP_RESTART=1']
            # F5 needs the single-disk scan only. Keep the existing HDD
            # stage on its original restart-check object and build flags.
            if name in ('restart-ui', 'restart-draft', 'restart-preview'):
                size_flags.append('-oe=0')
            if name == 'restart-preview':
                target_flags.append('-dRB_SETUP_PREVIEW=1')
            if name == 'restart-fat16':
                target_flags.append('-dRB_INSTALLED_FAT16=1')
        run(wcc,'-q','-3','-ms',*size_flags,*target_flags,'-ecc','-s','-zl','-zld','-w4','-wx','-i=include','-i='+str(destination),
            '-fo='+str(destination/(name+'.obj')),source)
    for name,source in (('ui','bios/ui.asm'),('disk','bios/disk.asm'),('probe','bios/rescue.asm'),('abi','runtime/abi.asm'),('arith','runtime/arith.asm'),('end','runtime/end.asm')):
        obj=destination/(name+'.obj');run(nasm,'-Werror','-f','obj','-I','./',source,'-o',obj);objects.append(obj)
    run(nasm,'-Werror','-f','obj','-I','./','-DRB_GEOMETRY_ONLY=1','bios/dos.asm','-o',destination/'geometry.obj')
    run(nasm,'-Werror','-f','obj','-I','./','-DRB_DOS_READ_ONLY=1','bios/dos.asm','-o',destination/'setup-geometry.obj')
    run(nasm,'-Werror','-f','obj','-DRB_FORMAT_COPY=1','bios/ata.asm','-o',destination/'fat-copy-io.obj')
    run(nasm,'-Werror','-f','obj','-DRB_ZERO_PAIR=1','bios/zero_span.asm','-o',destination/'installer-zero.obj')
    run(nasm,'-Werror','-f','obj','-DRB_FORMAT_COPY=1','-DRB_FORMAT_WRITE=1','bios/ata.asm','-o',destination/'fat-write-io.obj')
    run(nasm,'-Werror','-f','obj','-I'+str(destination)+'/', '-DRB_FORMAT_COPY=1','-DRB_INSTALL_VIEW=1',
        'bios/ata.asm','-o',destination/'install-view-io.obj')
    run(nasm,'-Werror','-f','obj','-I'+str(destination)+'/', '-DRB_FORMAT_COPY=1','-DRB_INSTALL_VIEW=1',
        '-DRB_INSTALLER_DRAFT=1','bios/ata.asm','-o',destination/'installer-draft-io.obj')
    run(nasm,'-Werror','-f','obj','-I'+str(destination)+'/', '-DRB_FORMAT_COPY=1','-DRB_INSTALL_VIEW=1',
        '-DRB_INSTALLER_DRAFT=1','-DRB_SETUP_RESTART=1','bios/ata.asm','-o',destination/'restart-io.obj')
    run(wcc,'-q','-3','-ms','-ecc','-s','-zl','-zld','-w4','-wx','-i=include','-dRB_FORMAT_COPY=1',
        '-fo='+str(destination/'fat-copy-identity.obj'),'core/mbr_ata.c')
    run(nasm,'-Werror','-f','obj','-I','./','bios/floppy.asm','-o',destination/'floppy.obj')
    run(nasm,'-Werror','-f','obj','-I','./','bios/handoff.asm','-o',destination/'vbr-handoff.obj')
    run(nasm,'-Werror','-f','obj','bios/end_cd.asm','-o',destination/'end-cd.obj')
    run(nasm,'-Werror','-f','obj','bios/install_media.asm','-o',destination/'media-devices.obj')
    run(nasm,'-Werror','-f','obj','-I','./','-DRB_MEDIA_STATE_WRITE=1','bios/floppy.asm','-o',destination/'media-state-write.obj')
    run(nasm,'-Werror','-f','obj','-I','./','-DRB_MBR_RESCUE_WRITE=1','bios/floppy.asm','-o',destination/'mbr-rescue-write.obj')
    run(nasm,'-Werror','-f','obj','-I','./','-DRB_RESERVATION_WRITE=1','bios/floppy.asm','-o',destination/'fixture-write.obj')
    run(nasm,'-Werror','-f','obj','-I','./','-DRB_ORIGINAL_WRITE=1','bios/floppy.asm','-o',destination/'original-write.obj')
    run(nasm,'-Werror','-f','obj','-I','./','-DRB_WITNESS_WRITE=1','bios/floppy.asm','-o',destination/'witness-write.obj')
    run(nasm,'-Werror','-f','obj','-I','./','-DRB_APPROVAL_WRITE=1','bios/floppy.asm','-o',destination/'approval-write.obj')
    run(nasm,'-Werror','-f','obj','bios/ata.asm','-o',destination/'ata-io.obj')
    run(nasm,'-Werror','-f','obj','-I','./','-DRB_ATA_HISTORY_WRITE=1','bios/floppy.asm','-o',destination/'ata-history-write.obj')
    run(nasm,'-Werror','-f','obj','-DRB_BACKUP_DISK=1','bios/ata.asm','-o',destination/'backup-ata.obj')
    run(wcc,'-q','-3','-ms','-ecc','-s','-zl','-zld','-w4','-wx','-i=include','-dRB_READ_ONLY_RECOVERY=1',
        '-fo='+str(destination/'backup-floppy.obj'),'core/mbr_floppy.c')
    run(nasm,'-Werror','-f','obj','-DRB_BACKUP_DISK=1','-DRB_RESTORE_MBR=1','bios/ata.asm','-o',destination/'restore-ata.obj')
    artifacts={};memory={}
    def remember(path):artifacts[path.name]=dict(bytes=path.stat().st_size,sha256=sha256(path))
    run(nasm,'-Werror','-f','obj','-DRB_BACKUP_DISK=1','-DRB_RESTORE_JOURNAL=1','bios/ata.asm','-o',destination/'journal-ata.obj')
    def floppy(name,payload):
        flags = ['-DRB_ATA_RECOVERY_PROFILE=1'] if name in ('mbr-target','backup-disk','mbr-restore','journal-recovery','profile-recovery','fat-plan','fat16-format','fat32-format','install-view','install-target-view') else []
        control = control_template(name)
        if name == 'installed-mbr':
            flags = ['-DRB_MBR_RESCUE_CONTROL=1']
        elif control:
            flags = ['-DRB_MEDIA_CONTROL=1']
            if name == 'installed-boot':
                flags.append('-DRB_INSTALLED_CONTROL=1')
        boot=destination/(name+'-boot.bin');run(nasm,'-Werror','-f','bin','-I','./','-DRB_RESCUE_BYTES='+str(len(payload)),
            '-DRB_RESCUE_CRC='+str(zlib.crc32(payload)),*flags,'boot/rescue.asm','-o',boot)
        image=destination/(name+'.img')
        image.write_bytes(make_image(boot.read_bytes(),payload,control=control))
        remember(boot);remember(image)
    for name,defines in (('retroboot-rescue',[]),('rescue-bss-fault',['-DRB_RESCUE_BAD_BSS=1']),
            ('t16',['-DRB_RESCUE_T16=1']),('rescue-model',['-DRB_RESCUE_MODEL=1']),('backup-model',['-DRB_RESCUE_BACKUP_MODEL=1']),
            ('backup-encode-model',['-DRB_RESCUE_ENCODE_MODEL=1']),
            ('backup-stream-model',['-DRB_RESCUE_STREAM_MODEL=1']),
            ('backup-live-model',['-DRB_RESCUE_LIVE_MODEL=1']),
            ('backup-verify-model',['-DRB_RESCUE_VERIFY_MODEL=1']),
            ('backup-disk',['-DRB_RESCUE_BACKUP_DISK=1']),('mbr-restore',['-DRB_RESCUE_MBR_RESTORE=1']),
            ('journal-recovery',['-DRB_RESCUE_JOURNAL_RECOVERY=1']),
            ('profile-recovery',['-DRB_RESCUE_PROFILE_RECOVERY=1']),('fat-plan',['-DRB_RESCUE_FAT_PLAN=1']),
            ('installed-boot',['-DRB_RESCUE_INSTALLED_BOOT=1']),('installed-mbr',['-DRB_RESCUE_INSTALLED_MBR=1']),
            ('install-plan',['-DRB_RESCUE_INSTALL_PLAN=1']),('install-view',['-DRB_RESCUE_INSTALL_VIEW=1']),
            ('installer',['-DRB_RESCUE_INSTALLER=1']),
            ('setup-restart',['-DRB_SETUP_RESTART=1']),
            ('install-media',['-DRB_RESCUE_INSTALL_MEDIA=1']),('install-target',['-DRB_RESCUE_INSTALL_MEDIA=1']),
            ('install-target-view',['-DRB_RESCUE_INSTALL_VIEW=1']),
            ('fat16-format',['-DRB_RESCUE_FAT16_FORMAT=1']),('fat32-format',['-DRB_RESCUE_FAT32_FORMAT=1']),
            ('mbr-provenance-model',['-DRB_RESCUE_PROVENANCE_MODEL=1']),
            ('mbr-restart',['-DRB_RESCUE_RESTART=1']),
            ('mbr-reserve',['-DRB_RESCUE_RESERVE=1']),
            ('mbr-original',['-DRB_RESCUE_ORIGINAL=1']),
            ('mbr-target',['-DRB_RESCUE_ATA_TARGET=1']),
            ('mbr-witness',['-DRB_RESCUE_FIRST_WITNESS=1']),
            ('mbr-review',['-DRB_RESCUE_REVIEW=1']),
            ('backup-records-model',['-DRB_RESCUE_RECORD_MODEL=1']),
            ('backup-boot-model',['-DRB_RESCUE_BOOT_MODEL=1']),
            ('backup-target-model',['-DRB_RESCUE_TARGET_MODEL=1']),
            ('backup-plan-model',['-DRB_RESCUE_PLAN_MODEL=1']),
            ('backup-payload-model',['-DRB_RESCUE_PAYLOAD_MODEL=1']),
            ('rescue-file-model',['-DRB_RESCUE_FILE_MODEL=1'])):
        obj,binary,mapfile=(destination/(name+suffix) for suffix in ('.obj','.bin','.map'))
        run(nasm,'-Werror','-f','obj','-I','./',*defines,'core/rescue_start.asm','-o',obj)
        extra=[destination/(n+'.obj') for n in ('model','fat-plan-core','fat-plan-tests')] if name=='rescue-model' else [destination/'backup.obj',destination/'backup-tests.obj'] if name=='backup-model' else []
        if name=='backup-encode-model':
            extra=[destination/(n+'.obj') for n in ('backup','backup-encode','backup-encode-tests')]
        if name=='backup-stream-model':
            extra=[destination/(n+'.obj') for n in ('backup-stream','backup-stream-tests',
                'backup-encode','backup-format','fingerprint')]
        if name=='backup-records-model':
            extra=[destination/(n+'.obj') for n in ('backup','backup-records','backup-links','saved-state','saved-record-io','saved-volume','backup-record-tests')]
        if name=='backup-boot-model':
            extra=[destination/(n+'.obj') for n in ('backup','backup-records','backup-links','saved-state','saved-record-io','saved-volume','backup-boot','fat-boot','backup-boot-tests')]
        if name=='rescue-file-model':
            extra=[destination/(n+'.obj') for n in ('rescue-file','rescue-file-tests')]
        if name=='backup-target-model':
            extra=[destination/(n+'.obj') for n in ('backup-target','backup-links','backup-target-tests','target-audit',
                'saved-state','saved-record-io','saved-volume')]
        if name in ('backup-plan-model','backup-payload-model'):
            test_object='backup-payload-tests' if name=='backup-payload-model' else 'backup-plan-tests'
            extra=[destination/(n+'.obj') for n in ('backup-plan',test_object,'backup-target','backup-links','fat-boot',
                'target-audit','saved-state','saved-record-io','saved-volume')]
        if name=='mbr-provenance-model':
            extra=[destination/(n+'.obj') for n in ('mbr-provenance','mbr-provenance-tests')]
        if name=='mbr-restart':
            extra=[destination/(n+'.obj') for n in ('mbr-restart-core','mbr-restart-tests','floppy')]
        if name=='mbr-witness':
            extra=[destination/(n+'.obj') for n in ('mbr-original-core','mbr-witness-core','mbr-restart-core','mbr-witness-tests','floppy','witness-write')]
        if name=='mbr-review':
            extra=[destination/(n+'.obj') for n in ('mbr-witness-core','mbr-reservation-core','mbr-restart-core',
                'mbr-approval-core','mbr-original-core','mbr-review-ui','mbr-witness-file','rescue-file','mbr-review-tests','floppy','approval-write')]
        if name=='mbr-target':
            extra=[destination/(n+'.obj') for n in ('mbr-original-core','mbr-target-ui','mbr-ata','ata-io','floppy',
                'ata-history-write','mbr-witness-core','mbr-reservation-core','mbr-restart-core','mbr-approval-core','mbr-review-ui','mbr-witness-file','rescue-file')]
        if name=='mbr-original':
            extra=[destination/(n+'.obj') for n in ('mbr-original-core','mbr-original-tests','floppy','original-write')]
        if name in ('mbr-original','mbr-witness','mbr-review','mbr-target'):
            extra.append(destination/'mbr-floppy.obj')
        if name=='mbr-reserve':
            extra=[destination/(n+'.obj') for n in ('mbr-restart-core','mbr-reservation-core',
                'mbr-reservation-tests','floppy','fixture-write')]
        if name=='backup-live-model':
            extra=[destination/(n+'.obj') for n in ('backup-live','backup-live-tests','backup-stream','backup-encode',
                'backup-plan','backup-target','backup-links','fat-boot','target-audit','saved-state','saved-record-io','saved-volume')]
        if name in ('backup-disk','backup-verify-model'):
            adapter = ['backup-verify-tests'] if name=='backup-verify-model' else ['backup-disk-ui','backup-store','backup-ata','mbr-ata','backup-floppy','floppy']
            extra=[destination/(n+'.obj') for n in (*adapter, 'backup-verify', 'mbr-restart-core',
                'backup', 'backup-records', 'backup-boot', 'backup-live', 'backup-stream', 'backup-encode',
                'backup-plan', 'backup-target', 'backup-links', 'fat-boot', 'target-audit',
                'saved-state', 'saved-record-io', 'saved-volume')]
        if name == 'install-plan':
            extra = [destination / (n + '.obj') for n in ('install-plan-ui', 'preview-layout', 'fat-plan-core', 'geometry')]
        if name == 'installer':
            extra = [destination / (n + '.obj') for n in ('installer-ui', 'installer-plan', 'installer-layout',
                'fat-plan-core', 'fat-image', 'geometry', 'installer-check', 'installer-zero',
                'installer-ide', 'media-devices', 'fat-copy-identity', 'installer-draft',
                'installer-prepare', 'installer-draft-io', 'floppy')]
        if name == 'setup-restart':
            extra = [destination / (n + '.obj') for n in ('restart-ui', 'end-cd', 'installer-plan', 'installer-layout',
                'fat-plan-core', 'fat-image', 'setup-geometry', 'restart-preview', 'installer-zero',
                'installer-ide', 'media-devices', 'fat-copy-identity', 'restart-draft', 'restart-io',
                'floppy', 'restart-fat16', 'restart-fat32', 'saved-volume', 'fingerprint', 'vbr-handoff')]
        if name in ('install-view', 'install-target-view'):
            extra = [destination / (n + '.obj') for n in (name + '-ui', 'install-layout', 'fat-plan-core',
                'geometry', 'ide-pair', 'fat-copy-identity', 'install-view-io', 'floppy')]
        if name in ('install-media', 'install-target', 'installed-boot', 'installed-mbr'):
            writer = 'mbr-rescue-write' if name == 'installed-mbr' else 'media-state-write'
            extra = [destination / (n + '.obj') for n in (name + '-ui', 'install-layout', 'fat-plan-core',
                'geometry', 'install-device', 'fat-copy-identity', 'fat-copy-io', 'media-devices', 'floppy', writer)]
        if name == 'installed-mbr':
            extra.append(destination/'installed-saved.obj')
        if name in ('installed-boot', 'installed-mbr'):
            extra.extend(destination / (n + '.obj') for n in ('installed-proof', 'installed-fat', 'saved-volume', 'fingerprint', 'vbr-handoff'))
        if name in ('install-target-view', 'install-target'):
            extra.extend(destination / (n + '.obj') for n in ('install-fat32', 'fat-image'))
        if name in ('fat-plan', 'fat16-format', 'fat32-format'):
            ui, io = ('fat-plan-ui', 'fat-copy-io') if name == 'fat-plan' else ('fat-format-ui', 'fat-write-io')
            extra = [destination / (n + '.obj') for n in (ui, io, 'fat-plan-core', 'geometry', 'saved-volume',
                'fat-review', 'fat-image', 'ide-pair', 'fat-copy-identity', 'fingerprint', 'floppy')]
        if name in ('mbr-restore', 'journal-recovery', 'profile-recovery'):
            adapter = ('mbr-restore-ui', 'restore-ata') if name == 'mbr-restore' else (name + '-ui', 'journal-ata', 'journal', 'dos-scope')
            extra = [destination / (n + '.obj') for n in (
                *adapter, 'backup-store', 'mbr-ata', 'backup-floppy', 'floppy',
                'mbr-restart-core', 'backup', 'backup-records', 'backup-boot', 'backup-target',
                'backup-links', 'fat-boot', 'target-audit', 'saved-state', 'saved-record-io', 'saved-volume')]
        if name == 't16':
            extra = [destination/(n+'.obj') for n in ('t16-ui', 'saved-volume', 'backup-format')]
        if name in ('retroboot-rescue','rescue-bss-fault'):
            extra=[destination/(n+'.obj') for n in ('rescue-ui','rescue-file','rescue-backup','floppy',
                'backup','backup-records','backup-links','saved-state','saved-record-io','saved-volume','backup-boot','backup-target','target-audit',
                'backup-plan','rescue-plan','fat-boot','backup-live','backup-stream','backup-encode')]
        if destination/'backup.obj' in extra or destination/'backup-plan.obj' in extra:
            extra.append(destination/'backup-format.obj')
        if destination/'backup-target.obj' in extra:
            extra.append(destination/'fingerprint.obj')
        linked=[obj,*objects[:-1],*extra,objects[-1]]
        if name in ('backup-disk','mbr-restore','journal-recovery','profile-recovery','installer','setup-restart'):
            linked.remove(destination / 'inspect.obj')  # interactive diagnosis belongs to the rescue UI
        if name in ('installer', 'setup-restart'):
            # The installer reconstructs complete canonical sectors for both
            # generations of the wizard format. Only reuse CRC/layout code.
            linked[linked.index(destination / 'config.obj')] = destination / 'installer-config.obj'
        run(wlink,'@core/stage2.wlink','name',binary,'option','map='+str(mapfile),'file',','.join(map(str,linked)))
        data=seal_payload(binary.read_bytes());binary.write_bytes(data);header=inspect_payload(data)
        symbols={n:int(a,16) for a,n in re.findall(r'^([0-9a-fA-F]{8})[+*]?\s+(\w+)\s*$',mapfile.read_text(),re.MULTILINE)}
        symbols={n:symbols[n] for n in ('rb_entry','rb_file_end','rb_bss_begin','rb_bss_end','_rb_rescue_initialized','_rb_rescue_bss')}
        if (symbols['rb_entry']!=32 or symbols['rb_file_end']!=len(data)
                or symbols['rb_bss_begin']!=header['bss_begin'] or symbols['rb_bss_end']!=header['bss_end']
                or not 32<=symbols['_rb_rescue_initialized']<=len(data)-2
                or not header['bss_begin']<=symbols['_rb_rescue_bss']<=header['bss_end']-32):raise ValueError('Rescue map/header mismatch')
        memory[name]=dict(header=header,segments=inspect_map(mapfile,header),symbols=symbols,
            headroom_bytes=check_headroom(header))
        remember(binary)
        if name not in ('installer', 'setup-restart'):
            floppy(name,data)
    for name in ('mbr-target.img','backup-disk.img','mbr-restore.img','journal-recovery.img','profile-recovery.img','fat-plan.img','fat16-format.img','fat32-format.img','install-view.img','install-target-view.img'):
        template = destination / name
        template.write_bytes(allocate_profile(template.read_bytes(), fat12_set))
        remember(template)
    for path in build_osr2(destination, nasm, wcc, wlink, run, seal_payload, make_image, language, installer_disk):
        remember(path)
    for name in ('setup-hdd', 'setup-switch', 'setup-target', 'setup-follow', 'setup-pair', 'setup-third', 'setup-fat3', 'setup-run3', 'setup-trio', 'setup-rescan', 'osr2-install', 'dos-p1', 'menu-install', 'win98-p3', 'win98-setup', 'three-menu-install', 'shared-data', 'shared-menu', 't15', 'fat-repair', 'stage-repair', 'switch-repair'):
        header = inspect_payload((destination / (name + '.bin')).read_bytes())
        memory[name] = dict(header=header, headroom_bytes=check_headroom(header),
                            segments=inspect_map(destination / (name + '.map'), header))
    for name in ('setup-stage2', 'setup-pair-stage2', 'setup-trio-stage2', 'dual-menu-stage2', 'three-menu-stage2', 'shared-menu-stage2'):
        header = inspect_stage2((destination / (name + '.bin')).read_bytes())
        memory[name] = dict(header=header, headroom_bytes=check_headroom(header),
                            segments=inspect_map(destination / (name + '.map'), header))
    remember(stage1)
    for installer in (False, True):
        for path in build_programs(destination, language, nasm, run, installer=installer):
            remember(path)
    for filename, data in original_media().items():
        media = destination / filename
        media.write_bytes(data)
        remember(media)
    witness = destination / 'mbr-witness.img'
    witness.write_bytes(witness_floppy(witness.read_bytes(), point=None, witness_id=bytes(15) + bytes([0x63])))
    remember(witness)
    review = destination / 'mbr-review.img'
    review.write_bytes(witness_floppy(review.read_bytes(), point=None, witness_id=bytes(15) + bytes([0x63]),
                                      approval_slot=True))
    remember(review)
    restart = destination / 'mbr-restart.img'
    restart.write_bytes(witness_floppy(restart.read_bytes()))
    remember(restart)
    histories = carrier_images()
    reserve = destination / 'mbr-reserve.img'
    reserve.write_bytes(witness_floppy(reserve.read_bytes(), witness_id=RESERVATION_WITNESS,
                                       carrier_id=RESERVATION_CARRIER))
    remember(reserve)
    data_floppy = destination / 'mbr-reserve-data.img'
    data_floppy.write_bytes(carrier_images(RESERVATION_CARRIER)['staged'])
    remember(data_floppy)
    cut_rom = destination / 'int13-reserve.rom'
    run(nasm, '-Werror', '-f', 'bin', '-I', './', '-DRB_RESERVE_INJECT=1',
        'tests/bios/int13_rom.asm', '-o', cut_rom)
    rom = bytearray(cut_rom.read_bytes())
    rom[-1] = -sum(rom) & 255
    cut_rom.write_bytes(rom)
    remember(cut_rom)
    for name in ('current', 'older'):
        carrier = destination / ('mbr-restart-' + name + '.img')
        carrier.write_bytes(histories[name])
        remember(carrier)
    payload=(destination/'retroboot-rescue.bin').read_bytes()
    bad=bytearray(payload);struct.pack_into('<H',bad,memory['retroboot-rescue']['symbols']['_rb_rescue_initialized'],0xDEAD)
    floppy('rescue-data-fault',seal_payload(bad))
    original=(destination/'retroboot-rescue.img').read_bytes()
    for name,offset in (('rescue-crc-fault',PAYLOAD_LBA*512+40),('rescue-header-fault',PAYLOAD_LBA*512+20)):
        bad=bytearray(original);bad[offset]^=1;p=destination/(name+'.img');p.write_bytes(bad);remember(p)
    for name in file_specs():
        p=destination/(name+'.img');p.write_bytes(file_fixture(original,name));remember(p)
    p=destination/'retroboot-rescue-demo.img';p.write_bytes(file_fixture(original,'file-demo'));remember(p)
    for suffix in ('','-chs','-resealed'):
        p=destination/('retroboot-rescue-stream'+suffix+'.img')
        p.write_bytes(put_backup(original,stream_reference(chs=suffix=='-chs',resealed=suffix=='-resealed'))[0]);remember(p)
    for name,spec in match_specs().items():
        p=destination/('match-'+name+'.img');p.write_bytes(match_floppy(original,spec));remember(p)
    for kind in sorted({s['kind'] for s in match_specs().values()}):
        size,extents=match_disk(kind);p=destination/('disk-match-'+kind+'.img');write_fixture(p,size,extents);remember(p)
    for kind in sorted({s['kind'] for s in plan_specs().values()}):
        size,extents=plan_disk(kind);p=destination/('disk-plan-'+kind+'.img');write_fixture(p,size,extents);remember(p)
    size,extents=plan_disk();p=destination/'retroboot-rescue-target-hdd.img';write_fixture(p,size,extents);remember(p)
    size,extents=plan_disk('bad-fsinfo');p=destination/'retroboot-rescue-bad-fsinfo-hdd.img';write_fixture(p,size,extents);remember(p)
    size,extents=plan_disk('bad-reference');p=destination/'retroboot-rescue-bad-reference-hdd.img';write_fixture(p,size,extents);remember(p)
    for name in HDD_CASES:
        size,extents=hdd_fixture(name);p=destination/('disk-'+name+'.img');write_fixture(p,size,extents);remember(p)
    changed_header=destination/'resealed-backup-header.raw';changed_header.write_bytes(match_backup(generation=2)[:512])
    changed_tail=destination/'resealed-original-tail.raw';changed_tail.write_bytes(resealed_original(True))
    tail_image=(destination/'match-resealed-file-tail.img').read_bytes()
    # Original-MBR payload is file sector five. Derive its physical address.
    tail_lba=file_chain(tail_image)[5];cylinder,within=divmod(tail_lba,36);head,sector=divmod(within,18)
    roms = [(mode, f'int13-{mode}.rom', mode < 20) for mode in range(23)]
    roms.append((1, 'int13-no-edd.rom', False))  # observe the UI during repeated profile reads
    for mode, rom_name, trace_reads in roms:
        extra=['-DRB_REPLACEMENT_SECTOR="'+str(changed_header if mode==17 else changed_tail)+'"'] if mode in (17,18) else []
        if mode==18:extra+=['-DRB_SAVED_CX='+str((cylinder<<8)|sector+1),'-DRB_SAVED_DH='+str(head)]
        p=destination/rom_name
        trace=['-DRB_RESCUE_TRACE=1'] if trace_reads else []
        run(nasm,'-Werror','-f','bin',*trace,'-DRB_ROM_MODE='+str(mode),*extra,'tests/bios/int13_rom.asm','-o',p)
        data=bytearray(p.read_bytes());data[-1]=-sum(data)&255;p.write_bytes(data);remember(p)
    manifest=dict(format_version=1,purpose='independent-read-only-rescue-diagnosis',ui=metadata(language),toolchain=lock,build_inputs=inputs,
        host_executable_sha256=dict(nasm=sha256(nasm),wcc=sha256(wcc),wlink=sha256(wlink)),memory=memory,artifacts=artifacts,hdd_cases=HDD_CASES)
    example=destination/'synthetic-container.rbb';example.write_bytes(backup_sources()[0]);remember(example)
    manifest['backup_encode_model']=dict(cases=encode_cases(),assertions=encode_assertions(),
        scope='metadata-sector encoding only; explicit payload CRC claims, no source capture or disk writes')
    manifest['backup_stream_model']=dict(cases=stream_cases(),assertions=stream_assertions(),
        scope='provisional container bytes from explicit sources; no live collection, destination durability or disk writes')
    manifest['backup_model']=dict(cases=backup_cases(),assertions=3*len(backup_cases()),
        scope='container-integrity-only; synthetic data, no live media match or restore')
    example=destination/'synthetic-records.rbb';example.write_bytes(record_fixture());remember(example)
    manifest['backup_records_model']=dict(cases=record_cases(),assertions=4*len(record_cases()),
        scope='saved partition/record consistency only; no filesystem completeness, live media match or restore')
    example=destination/'synthetic-boot-areas.rbb';example.write_bytes(boot_fixture());remember(example)
    manifest['backup_file_cases']=file_specs()
    manifest['backup_target_model']=dict(assertions=TARGET_ASSERTIONS,read_lbas=target_reads(),
        scope='two live metadata acquisitions compared with supplied claims; model only, no file import or restore')
    manifest['backup_plan_model']=dict(assertions=plan_assertions(),read_lbas=plan_reads(),
        cases=plan_cases(),scope='preliminary live ranges and complete FAT boot-area checks; no backup file, MBR approval or restore')
    manifest['backup_payload_model']=dict(assertions=payload_assertions(),read_lbas=payload_reads(),
        cases=payload_cases(),scope='validated live ranges and streamed payload CRCs; no retained bytes, MBR approval, export or restore')
    manifest['backup_live_model']=dict(assertions=live_assertions(),read_lbas=live_reads(),cases=live_cases(),
        scope='fresh live extent binding and provisional stream; explicit MBR roles, no BIOS integration, persistence, approval or restore')
    manifest['mbr_provenance_model'] = dict(assertions=PROVENANCE_ASSERTIONS,
        scope='first-install enrollment, explicit review decisions and role readback against synthetic endpoints')
    manifest['rescue_match_cases']=match_specs()
    manifest['rescue_plan_cases']=plan_specs()
    manifest['backup_boot_model']=dict(cases=boot_cases(),assertions=6*len(boot_cases()),
        scope='saved FAT reserved areas and READY VBR consistency; no live media match or restore')
    manifest['installer_fat'] = list(installer_disk.bits)
    if user_profiles is not None:
        manifest['installer_catalog'] = catalog_id(profiles)
    check_build_inputs(manifest, ROOT)
    (destination/'manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print(f'Built {destination.name}: FAT12 1440 KiB, payload {len(payload)} bytes',flush=True)
    return manifest

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--language',choices=LANGUAGES,default='en');p.add_argument('--repeat',action='store_true');a=p.parse_args()
    first=build(language=a.language)
    if a.repeat:
        if first!=build('rescue-repeat',a.language):raise ValueError('Repeated rescue build differs')
        print('Reproducibility: all rescue binaries, images and manifests are identical')
if __name__=='__main__':
    try:main()
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as error:print('Rescue build: '+str(error),file=sys.stderr);sys.exit(1)
