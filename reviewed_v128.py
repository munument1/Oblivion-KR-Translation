"""Reviewed Korean dialogue, quest and name corrections, applied after the 1.2.7 pipeline."""
from collections import defaultdict
import json
from pathlib import Path

from build_obcjk_overlay import records, validate, write
from build_vanilla_overlay import decode_english, sha256_file
from reviewed_dialogue import text_hash


def collect(path, wanted):
    found = {}
    for (kind, fid), _, parts, _ in records(path):
        if (kind, fid) not in wanted:
            continue
        field = wanted[kind, fid]
        occurrence, stage = 0, -1
        for index, (tag, raw, _) in enumerate(parts):
            if tag == b'INDX':
                stage = int.from_bytes(raw, 'little')
            if tag == field:
                key = kind, fid, occurrence
                if key in found:
                    raise ValueError(f'Duplicate record in {path.name}: {key}')
                found[key] = index, stage, raw
                occurrence += 1
    return found


REVIEWABLE_FIELDS = {
    'INFO': 'NAM1',
    'QUST': 'CNAM',
    **dict.fromkeys(('DIAL', 'NPC_', 'ARMO', 'BOOK', 'MISC', 'WEAP'), 'FULL'),
}


def apply(original, generated, temporary):
    rows = json.loads(Path(__file__).with_name('reviewed_v128.json').read_bytes())
    wanted, edits = {}, {}
    for ref, (kind, stage, english, prior, text) in rows.items():
        name, record = ref.split('/')
        if name != generated.name:
            continue
        fid, field, occurrence = record.split('.')
        if field != REVIEWABLE_FIELDS.get(kind) or not text or '\0' in text:
            raise ValueError(ref)
        key = kind.encode(), int(fid, 16)
        wanted[key] = field.encode()
        edits[(*key, int(occurrence))] = stage, english, prior, text
    if not edits:
        return None
    before = collect(original, wanted)
    current = collect(generated, wanted)
    changes = defaultdict(dict)
    skipped = []
    for key, (stage, english, prior, text) in edits.items():
        if (key not in before or key not in current or before[key][1] != stage
                or current[key][1] != stage or text_hash(decode_english(before[key][2])) != english
                or not current[key][2].endswith(b'\0')
                or b'\0' in current[key][2][:-1]
                or text_hash(current[key][2][:-1].decode('utf8')) != prior):
            skipped.append(f'{key[1]:08X}.{key[2]}')
            continue
        index, _, raw = current[key]
        changes[key[:2]][index] = wanted[key[:2]], raw, text.encode() + b'\0'
    count = 0
    if changes:
        write(generated, temporary, changes)
        count = validate(generated, temporary, changes)['changed_text_fields']
        temporary.replace(generated)
    return dict(applied=count, skipped=skipped, output_sha256=sha256_file(generated))
