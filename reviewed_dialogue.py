"""Apply source-anchored dialogue-only revisions to the verified obCJK build."""
from collections import defaultdict
import hashlib
import json
import re

from build_obcjk_overlay import records, validate, write
from build_vanilla_overlay import decode_english, normalize_source_text, sha256_file


def text_hash(text):
    return hashlib.sha256(normalize_source_text(text).encode('utf-8')).hexdigest()


def load(path):
    by_plugin = defaultdict(dict)
    allowed = {'Oblivion.esm', 'Knights.esp', 'DLCBattlehornCastle.esp', 'DLCThievesDen.esp',
               'DLCVileLair.esp', 'DLCHorseArmor.esp', 'DLCOrrery.esp'}
    for plugin, fid, index, source, prior, translated in json.loads(path.read_bytes()):
        if (plugin not in allowed or not 0 < fid <= 0xffffffff or not 0 <= index <= 255
                or not re.fullmatch('[a-f0-9]{64}', source)
                or not re.fullmatch('[a-f0-9]{64}', prior)
                or not translated or '\0' in translated or (fid, index) in by_plugin[plugin]):
            raise ValueError('Invalid or duplicate reviewed dialogue row')
        by_plugin[plugin][fid, index] = source, prior, translated
    return by_plugin


def responses(path, wanted):
    found = {}
    for (kind, fid), _, parts, _ in records(path):
        if kind != b'INFO' or fid not in wanted:
            continue
        if fid in found:
            raise ValueError(f'Duplicate INFO {fid:08X} in {path.name}')
        found[fid] = [(index, value) for index, (field, value, _) in enumerate(parts) if field == b'NAM1']
    return found


def apply(original, generated, temporary, rows):
    wanted = {fid for fid, _ in rows}
    en = responses(original, wanted)
    ko = responses(generated, wanted)
    changes = defaultdict(dict)
    rejected = 0
    for (fid, occurrence), (source_hash, prior_hash, translated) in rows.items():
        before = en.get(fid, ())
        current = ko.get(fid, ())
        if occurrence >= len(before) or occurrence >= len(current):
            rejected += 1
            continue
        _, source = before[occurrence]
        index, target = current[occurrence]
        if (not target.endswith(b'\0') or b'\0' in target[:-1]
                or text_hash(decode_english(source)) != source_hash):
            rejected += 1
            continue
        try:
            prior = target[:-1].decode('utf-8')
        except UnicodeDecodeError:
            rejected += 1
            continue
        if text_hash(prior) != prior_hash:
            rejected += 1
            continue
        if b'\r\n' in target:
            translated = normalize_source_text(translated).replace('\n', '\r\n')
        replacement = translated.encode('utf-8') + b'\0'
        if replacement != target:
            changes[b'INFO', fid][index] = b'NAM1', target, replacement
    if changes:
        write(generated, temporary, changes)
        result = validate(generated, temporary, changes)
        temporary.replace(generated)
        count = result['changed_text_fields']
    else:
        count = 0
    return {'applied': count, 'source_or_prior_mismatch': rejected,
            'output_sha256': sha256_file(generated)}
