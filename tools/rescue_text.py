"""Independent rescue catalog; reuse the existing exact CP437 C encoding."""
import hashlib
import json

try:
    from .installer_profiles import load_profiles
    from .ui_text import ROOT, LANGUAGES, c_literal, unique_keys
except ImportError:
    from installer_profiles import load_profiles
    from ui_text import ROOT, LANGUAGES, c_literal, unique_keys

KEYS = ('TITLE','READ_ONLY','SCOPE','LIMIT','READY','OK','BAD_LAYOUT','NO_DISK',
        'PARAMS','GEOMETRY','IO','CHANGED','CODES','DRIVES','ROUTE','CAPACITY',
        'GEOMETRY_LABEL','DISK_ID','CRC','SIGNATURE','COUNTS','LBA','HELP','IDENTITY',
        'B_SCOPE','B_LIMIT','B_MISSING','B_IO','B_FILE_BAD','B_BAD','B_OK','B_CODES','B_NESTED','B_COUNTS','B_SECTORS','B_READY','B_FILE_LBA','B_DISK_LBA','B_EXTENT','B_HELP','B_BOUNDARY',
        'T_SCOPE','T_LIMIT','T_OK','T_CAPACITY','T_GEOMETRY','T_IDENTITY','T_LAYOUT','T_CHANGED','T_BAD',
        'T_CODES','T_MEDIA','T_CRC','T_ADMIN','T_ROUTE','T_GENERATIONS','T_LBA','T_HELP','T_BOUNDARY',
        'P_SCOPE','P_LIMIT','P_OK','P_BAD','P_CODES','P_ERROR','P_COUNTS','P_SECTORS',
        'P_TABLE','P_PAGE','P_HELP','P_BOUNDARY','P_MBR','P_BOOT',
        'S_SCOPE','S_LIMIT','S_OK','S_BAD','S_COUNT','S_HELP','S_REPROBE','S_DIFFER',
        'A_MENU','A_DATA','A_BACK','A_SAVE_DATA','A_SAVE_BACK','A_DIFF','A_NEXT','A_DECIDE','A_YES','A_TARGET','A_CARRIER','A_SECTORS',
        'D_MODEL','D_SERIAL','D_PROFILE','D_EXPECT','D_LIVE','D_ABSENT','D_WRONG','D_ACTION','D_INSERT','D_CANCEL','D_CAPTURE_FAIL',
        'D_MENU','D_FIRST','D_BACK','D_SAVE_BACK','D_BOTH','D_REC_EXPECT','D_REC_LIVE',
        'D_REC_CAP','D_REC_ABSENT','D_REC_WRONG','D_REC_LABEL','D_REC_FIRST','D_REC_REVIEW',
        'VERIFY_TITLE','VERIFY_COUNT','VERIFY_DAMAGE','VERIFY_APPROVAL',
        'STORE_MENU','STORE_SAVE','STORE_VERIFY','STORE_EMPTY','STORE_USED','STORE_MEDIA',
        'STORE_SOURCE','STORE_HISTORY','STORE_FAILED','STORE_DONE','STORE_READ','STORE_REV','STORE_CANCEL','PAIR_MENU',
        'RESTORE_CHECK','RESTORE_BACKUP','RESTORE_TARGET','RESTORE_SCOPE_BAD','RESTORE_INTACT',
        'RESTORE_SCOPE','RESTORE_KEEP','RESTORE_CONFIRM','RESTORE_CANCEL','RESTORE_CHANGED','RESTORE_IO','RESTORE_DONE',
        'JR_SCOPE','JR_HEADER','JR_CONFIRM','JR_DONE','JR_INTACT','JR_BAD',
        'JR_SNAPSHOT','JR_CONFIRM_BOTH','JR_SNAPSHOT_DONE','JR_PREPARED','JR_PARTIAL','JR_MBR','JR_DELTA',
        'JR_APPLY','JR_MBR_DONE','JR_INCOMPLETE','JR_PREPARE_HEADER','JR_PREPARE_APPLY','JR_PREPARE_DONE',
        'JR_UNFINISHED','JR_DISCARD','JR_DISCARDED','JR_BASELINE',
        'PR_SEQUENCE','PR_PROFILE','PR_UNDO','PR_FINISH','PR_SECTORS','PR_CONFIRM','PR_IDLE','PR_BAD','PR_UNDONE')
KEYS += tuple('FP_' + key for key in (
    'TITLE', 'SCOPE', 'SELECT', 'CHOICES', 'AUTO', 'TARGET', 'VOLUME', 'SPC', 'FATSIZE',
    'CLUSTERS', 'RESERVED', 'ROOT', 'DATA', 'BOOT', 'INFO', 'ZERO', 'OTHER', 'BPB16',
    'BPB32', 'TARGET_BAD', 'RANGE', 'CHS', 'EDD', 'SIZE_BAD', 'COUNT_BAD', 'DEVICE', 'TABLE', 'IO', 'CHANGED'))
KEYS += tuple('FR_' + key for key in (
    'MODE', 'OFFER', 'READING', 'SOURCE', 'COPY', 'PROFILE', 'SOURCE_BAD', 'COPY_BAD', 'LBA28',
    'IO', 'DIFFERENT', 'ERROR_LBA', 'SPAN', 'SECTORS', 'NONZERO', 'LOSS', 'CONFIRM', 'CANCEL', 'WRONG', 'DONE'))
KEYS += tuple('FW_' + key for key in (
    'TITLE', 'TICKET', 'LAYOUT', 'FLUSH', 'FOREIGN', 'BACKUP', 'COUNT', 'TOTAL', 'ORIGINAL',
    'PARTIAL', 'FORMAT', 'RESTORE', 'CONFIRM', 'CANCEL', 'WRITING', 'RESTORING', 'IO'))
KEYS += ('FW_LIMIT', 'FW32_TITLE', 'FW32_FORMAT', 'FW32_WRITING', 'FW32_EXISTING')
KEYS += tuple('IP_' + key for key in (
    'TITLE', 'SCOPE', 'OS', 'SLOT', 'GEOMETRY', 'DISK', 'LAYOUT', 'SYSTEM_SLOT', 'DOS_FAT', 'CHS_FAT', 'ONLY_FAT16', 'ONLY_FAT32',
    'OCCUPIED', 'BOOT_CLEAR', 'VIEW', 'COLUMNS', 'BYTES', 'SECTORS', 'REPEAT', 'CHANGED'))
KEYS += tuple('IV_' + key for key in (
    'TITLE', 'BACKUP', 'FOREIGN', 'PARTIAL', 'ORIGINAL', 'RESTORE', 'APPLY', 'IO'))
KEYS += tuple('IM_' + key for key in (
    'TITLE', 'ISOLATE', 'VIEW', 'STATE', 'ACTIVE', 'PENDING', 'OFFER', 'CONFIRM', 'WRITE',
    'REBOOT', 'STOP', 'DOS_TITLE', 'DOS_OK', 'DOS_BAD', 'BIOS_ERROR', 'BIOS_COUNT', 'BDA_COUNT',
    'PRIMARY_SLAVE', 'SECONDARY_MASTER', 'SECONDARY_SLAVE'))
KEYS += tuple('IT_' + key for key in ('TITLE', 'CHECK', 'READY', 'STOP', 'FOREIGN', 'DOS_TITLE', 'DOS_OK', 'DOS_BAD'))
KEYS += tuple('IB_' + key for key in ('TITLE', 'WITNESS', 'SAVE', 'START', 'VOLUME', 'FILES', 'CHANGED', 'FLOPPY', 'WRITE', 'SAVED'))
KEYS += tuple('MR_' + key for key in (
    'TITLE', 'REQUEST', 'RETURN', 'SAVED', 'START', 'DIFFER', 'PROOF', 'MEDIUM', 'PARTIAL', 'WRITE', 'NATIVE', 'TAIL'))
KEYS += (
    'T16_TITLE', 'T16_OK', 'T16_MISSING', 'T16_IO', 'T16_DIRECTORY', 'T16_FAT_HEADER',
    'T16_CHAIN', 'T16_HEADER', 'T16_CRC', 'T16_SHARED', 'T16_FORMAT', 'T16_ID', 'T16_PROFILE',
    'T16_DISK', 'T16_ADMIN', 'T16_LAYOUT', 'T16_BPB', 'T16_ROOT_IO', 'T16_CHANGED', 'T16_MATCH',
    'T16_DIFFER', 'T16_INCOMPLETE', 'T16_DIFF_LBA', 'T16_AMBIGUOUS', 'T16_GENERATION',
    'T16_CONFLICT',
)
# Maximum lengths for fields on the 80-column installer pages.
INSTALLER_WIDTHS = {
    **{'WZ_BOOT_' + k: 76 for k in ('MENU', 'FIRST', 'SECOND', 'THIRD', 'HDD', 'RESCUE')},
    **{'WZ_FAT3_' + k: 72 for k in ('NEED', 'HOLD', 'TITLE', 'DONE', 'MEDIA', 'HINT')},
    **{'WZ_RUN3_' + k: 72 for k in (
        'NEED', 'HOLD', 'FIRST', 'NEXT', 'RETURN', 'LIMIT', 'KEYS', 'DONE', 'BAD', 'WRITE',
    )},
    'WZ_RESTART_HINT': 72, 'WZ_RESTART_NEED': 72, 'WZ_RESTART_SCAN': 72,
    'WZ_RESTART_VOLUME': 72, 'WZ_RESTART_FILES': 72, 'WZ_RESTART_HOLD': 72,
    'WZ_VOLUME_NOTICE': 72, 'WZ_VOLUME_PAIR': 29, 'WZ_VOLUME_ASK': 72,
    'WZ_VOLUME_KEYS': 74, 'WZ_VOLUME_CHANGED': 72,
    'WZ_RESTART_FIRST': 72, 'WZ_RESTART_NEXT': 72, 'WZ_RESTART_DIRECT': 72,
    'WZ_RESTART_PENDING': 72, 'WZ_RESTART_CHECK': 72,
    'WZ_RESTART_CONFIRM': 72, 'WZ_RESTART_READY': 74, 'WZ_RESTART_IO': 72,
    'WZ_TRIAL_OFFER': 72, 'WZ_TRIAL_START': 72, 'WZ_TRIAL_NOTE': 72,
    'WZ_TRIAL_CODE': 22, 'WZ_TRIAL_BOOT': 74, 'WZ_TRIAL_RETURN': 72,
    'WZ_TRIAL_PENDING': 72, 'WZ_TRIAL_RECORDED': 72, 'WZ_TRIAL_HINT': 72,
    'WZ_TRIAL_INPUT': 72, 'WZ_TRIAL_WRONG': 72, 'WZ_TRIAL_REVIEW': 74,
    'WZ_TRIAL_ASK': 72, 'WZ_TRIAL_KEY': 1, 'WZ_TRIAL_KEYS': 74,
    'WZ_TRIAL_LIMIT': 72, 'WZ_TRIAL_STAGED': 72, 'WZ_TRIAL_SAVE': 72,
    'WZ_TRIAL_MARK': 72, 'WZ_TRIAL_DONE': 72, 'WZ_TRIAL_STOP': 72,
    'WZ_SWITCH_SCAN': 72, 'WZ_SWITCH_NEED': 72, 'WZ_SWITCH_HOLD': 72, 'WZ_SWITCH_BAD': 72,
    'WZ_SWITCH_NEW': 72, 'WZ_SWITCH_RESUME': 72, 'WZ_SWITCH_DONE': 72,
    'WZ_SWITCH_LIMIT': 72, 'WZ_SWITCH_IO': 72, 'WZ_SWITCH_WRITE': 72,
    'WZ_FOLLOW_HINT': 72, 'WZ_FOLLOW_NEED': 72, 'WZ_FOLLOW_HOLD': 72, 'WZ_FOLLOW_FIRST': 72,
    'WZ_FOLLOW_NEXT': 72, 'WZ_FOLLOW_RETURN': 72, 'WZ_FOLLOW_RESUME': 72, 'WZ_FOLLOW_LIMIT': 72,
    'WZ_FOLLOW_KEYS': 74, 'WZ_FOLLOW_DONE': 72, 'WZ_FOLLOW_BAD': 72, 'WZ_FOLLOW_WRITE': 72,
    'WZ_SECOND_NEED': 72, 'WZ_SECOND_HOLD': 72, 'WZ_SECOND_TITLE': 72, 'WZ_SECOND_LIMIT': 72,
    'WZ_SECOND_WRITE': 72, 'WZ_SECOND_DONE': 72, 'WZ_SECOND_MEDIA': 72,
    'WZ_NEXT_KEYS': 74, 'WZ_NEXT_SCAN': 72, 'WZ_NEXT_HOLD': 72,
    'WZ_NEXT_DONE': 72, 'WZ_NEXT_LIMIT': 72,
    'WZ_THIRD_CHECK': 72, 'WZ_THIRD_NEED': 72, 'WZ_THIRD_BLOCK': 72,
    'WZ_THIRD_NEW': 72, 'WZ_THIRD_ACTIVE': 72, 'WZ_THIRD_STOP': 72,
    'WZ_THIRD_SCAN': 72, 'WZ_THIRD_HOLD': 72, 'WZ_THIRD_DONE': 72, 'WZ_THIRD_LIMIT': 72,
    'WZ_TRIAL_CRC': 72, 'WZ_TRIAL_MAX': 72,
    **{'WZ_PAIR_' + k: 72 for k in (
        'INSTALL', 'NEED', 'MENU', 'START', 'CHANGE', 'RESUME', 'CONFIRM', 'STOP', 'IO', 'DEPLOY_IO',
    )},
    'WZ_PAIR_CURRENT': 11,
    **{'WZ_TRIO_' + k: 72 for k in (
        'INSTALL', 'NEED', 'MENU', 'START', 'CHANGE', 'RESUME', 'COMMIT', 'BAD', 'IO', 'DEPLOY_IO')},
    'WZ_HD_TITLE': 47, 'WZ_HD_PLANNED': 32, 'WZ_HD_HOLD': 66,
    'WZ_RESCAN_TITLE': 47, 'WZ_RESCAN_MBR': 66, 'WZ_RESCAN_FOREIGN': 66,
    **{'WZ_RESCAN_' + k: 72 for k in ('MATCH', 'KEYS', 'RETRY', 'CANCELLED', 'DEVICE', 'LAYOUT',
                                     'HISTORY', 'SWITCH', 'IO', 'UNSTABLE', 'HEADERS')},
    **{'WZ_RESCAN_' + k: 35 for k in ('BASE', 'SAME', 'CHANGED', 'INVALID', 'TYPE', 'EXTENT', 'TABLE')},
    'WZ_DIFF_SAVED': 11,
    **{'WZ_DIFF_' + k: 72 for k in ('CHANGED', 'UNVERIFIED', 'SCOPE', 'HELP', 'KEYS', 'STOP')},
    **{'WZ_DIFF_' + k: 20 for k in ('CURRENT', 'BOOT', 'SERIAL', 'FILES', 'BYTES')},
    **{'WZ_HD_' + k: 72 for k in (
        'NEED', 'SCAN', 'FOREIGN', 'SOURCE', 'USED', 'BIND',
        'INSTALL', 'RESUME', 'REPAIR', 'WINDOWS', 'RANGE', 'TAIL', 'CONFIRM',
        'KEYS', 'ASK', 'YES', 'SAVE', 'IO', 'OK',
        'DONE', 'NEXT', 'MENU', 'START', 'STOP',
    )},
    'WZ_TITLE': 47, 'WZ_SLOTS': 21, 'WZ_REVIEW': 21, 'WZ_CHECK': 21, 'WZ_SECTORS': 10,
    'WZ_COLUMNS': 72, 'WZ_LOCKED': 20, 'WZ_NONE': 22, 'WZ_EXTENDED': 71, 'WZ_ORDER': 71,
    'WZ_LIMIT': 72, 'WZ_RAM': 72, 'WZ_CHOOSE': 64, 'WZ_KEYS': 74, 'WZ_EDIT': 74, 'WZ_EMPTY': 72,
    'WZ_OCCUPIED': 72, 'WZ_PART': 30, 'WZ_METADATA': 30, 'WZ_ISOLATE': 72, 'WZ_BYTES': 72,
    'WZ_SAME': 71, 'WZ_OBSERVED': 72, 'WZ_PROJECTED': 72, 'WZ_RESTORE': 37, 'WZ_SHARES': 72,
    'WZ_LAST': 72, 'WZ_NEXT': 74, 'WZ_FINAL_KEYS': 74, 'WZ_SCAN': 72, 'WZ_STOP': 72, 'WZ_RETRY': 74,
    'WZ_DONE': 72, 'WZ_BACKUP': 72, 'WZ_DONE_KEYS': 74, 'WZ_END': 72,
    'WZ_PAIR_KEYS': 74, 'WZ_IDENTIFY': 72, 'WZ_CHECKING': 72, 'WZ_CANCEL': 74, 'WZ_RECHECK': 72,
    'WZ_PROFILE': 72, 'WZ_PAIR_BIOS': 72, 'WZ_FOREIGN': 72, 'WZ_USED': 72,
    'WZ_COPY_USED': 72, 'WZ_PAIR_DONE': 72, 'WZ_MATCHED': 72, 'WZ_SCOPE': 72,
    'WZ_DRAFT_BAD': 72, 'WZ_DRAFT_OWNER': 72, 'WZ_DRAFT_BACKUP': 72,
    'WZ_DRAFT_BUSY': 72, 'WZ_DRAFT_DAMAGED': 72, 'WZ_DRAFT_LOADED': 72,
    'WZ_DRAFT_EMPTY': 72, 'WZ_DRAFT_MAX': 72, 'WZ_DRAFT_IO': 72,
    'WZ_DRAFT_STOP': 72, 'WZ_DRAFT_SCAN': 72, 'WZ_DRAFT_CANCEL': 74,
    'WZ_DRAFT_TITLE': 72, 'WZ_DRAFT_LIMIT': 72, 'WZ_DRAFT_CONFIRM': 72, 'WZ_DRAFT_READY': 74,
    'WZ_DRAFT_ID': 11, 'WZ_DRAFT_INPUT': 9, 'WZ_DRAFT_SHORT': 72, 'WZ_DRAFT_FULL': 72,
    'WZ_DRAFT_WRONG': 72, 'WZ_DRAFT_HEX': 72,
    'WZ_DRAFT_WRITE': 13, 'WZ_DRAFT_SAVING': 72, 'WZ_DRAFT_KEYS': 74,
    'WZ_DRAFT_SAME': 72, 'WZ_DRAFT_SAVED': 72, 'WZ_DRAFT_GEN': 10, 'WZ_DRAFT_REV': 4,
    'WZ_DRAFT_SIZE': 10,
    'WZ_DRAFT_TITLEBAR': 13, 'WZ_IDE_DISKS': 72, 'WZ_IDE_CD': 72,
    'WZ_PLAN_OFFER': 72, 'WZ_PLAN_TITLE': 72, 'WZ_PLAN_LIMIT': 72, 'WZ_PLAN_CONFIRM': 72,
    'WZ_PLAN_READY': 74, 'WZ_PLAN_SAVED': 72, 'WZ_PLAN_FOUND': 72, 'WZ_PLAN_FIRST': 36,
    'WZ_PLAN_VERIFY': 72, 'WZ_PLAN_EXIT': 74, 'WZ_PLAN_BAD': 72, 'WZ_PLAN_LOCKED': 72,
    'WZ_PREFIX': 72, 'WZ_PREP_IO': 72, 'WZ_PREP_TITLE': 43,
    'WZ_PREP_RESUME': 43, 'WZ_PREP_COUNT': 32, 'WZ_PREP_CONFIRM': 72,
    'WZ_PREP_READY': 74, 'WZ_PREP_CHECK': 72, 'WZ_PREP_WRITE': 72,
    'WZ_PREP_HOLD': 72, 'WZ_PREP_KEYS': 74, 'WZ_PREP_DONE': 72,
    'WZ_PREP_FIRST': 36, 'WZ_PREP_STOP': 72, 'WZ_PREP_EXIT': 74,
    'WZ_PREP_MODE': 13,
    'WZ_MEDIA_RESTART': 72, 'WZ_MEDIA_DISKS': 72, 'WZ_MEDIA_KEYS': 74,
    'WZ_MEDIA_TITLE': 43, 'WZ_MEDIA_LIMIT': 72, 'WZ_MEDIA_CONFIRM': 72,
    'WZ_MEDIA_READY': 74, 'WZ_MEDIA_CHECK': 72, 'WZ_MEDIA_WRITE': 72,
    'WZ_MEDIA_PENDING': 72, 'WZ_MEDIA_BOOT': 72, 'WZ_MEDIA_FLOPPY': 72,
    'WZ_MEDIA_STOP': 72, 'WZ_MEDIA_VOL': 50, 'WZ_MEDIA_MODE': 13,
    'WZ_DOS_TITLE': 72, 'WZ_DOS_OK': 72, 'WZ_DOS_BAD': 72,
}
KEYS += tuple(INSTALLER_WIDTHS)
WIDTHS = dict.fromkeys(KEYS,74)
WIDTHS.update(INSTALLER_WIDTHS)
WIDTHS.update(dict.fromkeys(KEYS[12:22],28));WIDTHS.update(TITLE=60,READ_ONLY=13)

WIDTHS.update(dict.fromkeys(('B_CODES','B_NESTED','B_COUNTS','B_SECTORS','B_READY','B_FILE_LBA','B_DISK_LBA','B_EXTENT'),28))
WIDTHS.update(dict.fromkeys(('T_CODES','T_MEDIA','T_CRC','T_ADMIN','T_ROUTE','T_GENERATIONS','T_LBA'),28))

WIDTHS['T_MEDIA'] = 24
WIDTHS.update(dict.fromkeys(('P_CODES','P_ERROR','P_COUNTS','P_SECTORS','P_PAGE'),28))
WIDTHS.update(P_MBR=19,P_BOOT=19,S_COUNT=28)

def catalog_path(language):
    if language not in LANGUAGES:raise ValueError('Unsupported rescue language')
    return ROOT/'ui/rescue'/(language+'.json')

def validate(strings):
    if not isinstance(strings,dict) or set(strings)!=set(KEYS):raise ValueError('Unexpected rescue text keys')
    for key,value in strings.items():
        if not isinstance(value,str) or not value or any(ord(c)<32 or ord(c)==127 for c in value):
            raise ValueError('Invalid rescue text: '+key)
        try:data=value.encode('cp437')
        except UnicodeEncodeError as error:raise ValueError('Not CP437: '+key) from error
        if len(data)>WIDTHS[key]:raise ValueError('Rescue text exceeds field: '+key)
    return strings

def _catalog(language, profiles):
    if profiles is None:
        profiles = load_profiles()
    strings = validate(json.loads(catalog_path(language).read_text(encoding='utf-8'), object_pairs_hook=unique_keys))
    systems = '    '.join(f'{i}  {p.title}' for i, p in enumerate(profiles, 1))
    if strings['IP_OS'].count('{systems}') != 1:
        raise ValueError('IP_OS requires one {systems} placeholder')
    if strings['WZ_EDIT'].count('{last}') != 1:
        raise ValueError('WZ_EDIT requires one {last} placeholder')
    strings['WZ_EDIT'] = strings['WZ_EDIT'].replace('{last}', str(len(profiles)))
    prompt = strings['IP_OS'].replace('{systems}', systems)
    multiline = len(prompt) > WIDTHS['IP_OS']
    if multiline:
        # The read-only preview prints each choice separately in this case.
        prompt = strings['IP_OS'].replace('{systems}', '').strip()
    strings['IP_OS'] = prompt
    return validate(strings), multiline

def load_catalog(language, profiles=None):
    return _catalog(language, profiles)[0]

def render_header(language, profiles=None):
    strings, multiline = _catalog(language, profiles)
    return ('/* Generated rescue catalog; CP437 bytes. */\n#define RB_RS_LANGUAGE "'+language+'"\n'
            + ('#define RB_IP_LIST 1\n' if multiline else '')
            +'\n'.join('#define RB_RS_'+key+' '+c_literal(strings[key]) for key in KEYS)+'\n')

def metadata(language):
    return dict(language=language,encoding='cp437',catalog_sha256=hashlib.sha256(catalog_path(language).read_bytes()).hexdigest())

def output_name(kind,language):
    if kind not in ('rescue','rescue-repeat','rescue-test') or language not in LANGUAGES:raise ValueError('Unknown rescue output')
    return kind if language=='en' else kind+'-'+language
