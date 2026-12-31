# OBCJK UTF-8 installer. Release builds do not include legacy translation inventories.
from pathlib import Path
tables = [
    'canonical_translation_v2.csv',
    'reviewed_v128.json',
    'reviewed_dialogue_v125.json',
    'script_messages_v126.json',
    'canonical_ui_supplement_v1.csv',
    'canonical_nexus_56688_fur_v1.csv',
    'canonical_issue24_25_fixes_v1.csv',
    'canonical_book_title_overrides_v1.csv',
    'canonical_locations_v2.csv',
    'issue6_book_markup_manifest_v1.json',
    'menu_gmst_existing_105.csv',
    'menu_gmst_new_821.csv',
]
a = Analysis(['install_obcjk.py'], pathex=[], binaries=[],
    datas=[(name, '.') for name in tables] + [
        (str(path), str(path.parent)) for path in Path('assets').rglob('*')
        if path.is_file() and 'source_changes' not in path.parts
    ] + [('video_subtitles', 'video_subtitles')],
    hiddenimports=['build_vanilla_overlay', 'build_obcjk_release', 'build_obcjk_locations',
                   'build_gate_messages', 'diagnose_display',
                   'master_layout', 'build_script_messages', 'build_shrine_messages', 'script_message_literals', 'build_video_subtitles', 'obcjk_runtime', 'winreg',
                   'claude_issue8_crate', 'claude_issue8_amber',
                   'issue8_reporter_term_patch', 'issue8_remaining_term_patch',
                   'issue8_context_verified_patch', 'issue8_cupboard_patch',
                   'issue8_glossary_exceptions', 'reviewed_semantics', 'issue24_25_followup'],
    hookspath=[], hooksconfig={}, runtime_hooks=[], excludes=[], noarchive=False, optimize=0)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name='OblivionKRBuilder',
    debug=False, bootloader_ignore_signals=False, strip=False, upx=False, upx_exclude=[],
    runtime_tmpdir=None, console=True, disable_windowed_traceback=False,
    argv_emulation=False, target_arch=None, codesign_identity=None, entitlements_file=None)
