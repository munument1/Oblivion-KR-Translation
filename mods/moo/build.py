"""Build a MOO 5.1 Korean review build from the versioned translation table and exact inputs."""
import argparse
from collections import defaultdict
import csv
import hashlib
from itertools import zip_longest
import json
from pathlib import Path
import re
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from build_obcjk_overlay import records, write

sys.path.insert(0, str(HERE.parent / 'ooo_enhanced'))
from build import FORMAT, verify_script
from bytecode import replace_strings


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(english, previous_korean, output):
    spec = json.loads((HERE / 'sources_5.1.json').read_bytes())
    if digest(english) != spec['source_sha256'] or digest(previous_korean) != spec['prior_kr_sha256']:
        raise ValueError('MOO source or prior Korean plugin did not match the verified versions.')
    table = HERE / 'translations_5.1.csv'
    if digest(table) != spec['translation_sha256']:
        raise ValueError('MOO translations changed.')
    if output.exists():
        raise FileExistsError(output)
    planned = defaultdict(dict)
    labels = 0
    with table.open(encoding='utf-8-sig', newline='') as file:
        for row in csv.DictReader(file):
            key = row['kind'].encode(), int(row['fid'], 16)
            offset = int(row['index'])
            if offset in planned[key]:
                raise ValueError(f'Duplicate text address {key} {offset}')
            planned[key][offset] = row
            labels += 1

    wanted = {int(fid, 16) for fid in spec['verified_previous_scripts']}
    previous = {key: parts for key, _, parts, _ in records(previous_korean)
                if key[0] == b'SCPT' and key[1] in wanted}
    messages = defaultdict(dict)
    for row in spec['verified_messages']:
        messages[int(row['fid'], 16)][row['english']] = row['korean']
    script_tags = {b'SCDA', b'SCHR', b'SCTX'}
    changes = defaultdict(dict)
    transferred = 0
    patched_literals = 0

    for key, _, parts, _ in records(english):
        kind, fid = key
        for index, row in planned.get(key, {}).items():
            tag, old, _ = parts[index]
            if tag.decode() != row['tag'] or old.rstrip(b'\0').decode('cp1252') != row['english']:
                raise ValueError(f'Unexpected source text for {key} {index}')
            if FORMAT.findall(row['english']) != FORMAT.findall(row['korean']):
                raise ValueError(f'Changed format arguments for {key} {index}')
            target = row['korean'].encode('utf8') + (b'\0' if old.endswith(b'\0') else b'')
            if target != old:
                changes[key][index] = tag, old, target
        if kind != b'SCPT':
            continue
        if fid in wanted:
            old_script = previous[key]
            if [(t,v) for t,v,_ in old_script if t not in script_tags] != [(t,v) for t,v,_ in parts if t not in script_tags]:
                raise ValueError(f'Prior script metadata mismatch for {key}')
            translated_parts = {t:v for t,v,_ in old_script if t in script_tags}
            for index, (tag, value, _) in enumerate(parts):
                if tag in translated_parts and value != translated_parts[tag]:
                    changes[key][index] = tag, value, translated_parts[tag]
            transferred += 1
        elif fid in messages:
            positions = {tag:(i, value) for i, (tag, value, _) in enumerate(parts)}
            script_index, script = positions[b'SCDA']
            header_index, header = positions[b'SCHR']
            source_index, source = positions[b'SCTX']
            mapping = messages[fid]
            result, edits = replace_strings(script, mapping)
            actual = {en: ko for _, en, ko in edits}
            if actual != mapping:
                raise ValueError(f'Message missing in compiled script {key}')
            verify_script(script, result, mapping)
            new_header = bytearray(header)
            if struct.unpack_from('<I', header, 8)[0] != len(script):
                raise ValueError(f'Script length mismatch {key}')
            struct.pack_into('<I', new_header, 8, len(result))
            text = source.rstrip(b'\0').decode('cp1252')
            localized = re.sub(r'"([^"\r\n]+)"', lambda m: f'"{mapping.get(m[1], m[1])}"', text)
            changes[key][script_index] = b'SCDA', script, result
            changes[key][header_index] = b'SCHR', header, bytes(new_header)
            changes[key][source_index] = b'SCTX', source, localized.encode('utf8') + (b'\0' if source.endswith(b'\0') else b'')
            patched_literals += len(edits)

    if sum(len([p for p in fields.values() if p[0] not in script_tags]) for fields in changes.values()) != labels:
        raise ValueError('Display field coverage does not match the translation table.')
    output.mkdir(parents=True)
    target = output / english.name
    write(english, target, changes)
    for a, b in zip_longest(records(english), records(target)):
        if a is None or b is None:
            raise ValueError('Record count changed.')
        key, header, parts, groups = a
        key2, header2, parts2, groups2 = b
        if (key, header[:4] + header[8:], groups) != (key2, header2[:4] + header2[8:], groups2):
            raise ValueError(f'Record structure changed {key}')
        if len(parts) != len(parts2):
            raise ValueError(f'Field count changed {key}')
        for index, ((tag, old, raw), (new_tag, new, new_raw)) in enumerate(zip(parts, parts2, strict=True)):
            permitted = changes.get(key, {}).get(index)
            if tag != new_tag or (permitted != (tag,old,new) if permitted else raw != new_raw):
                raise ValueError(f'Unexpected change in {key} field {index}')
    ini_counts = {}
    for name, info in spec['ini_files'].items():
        source_ini = english.parent / name
        if digest(source_ini) != info['sha256']:
            raise ValueError(f'Wrong INI version: {name}')
        lines = source_ini.read_bytes().decode('cp1252').splitlines(keepends=True)
        for change in info['lines']:
            index = change['index']
            source_line = change['source']
            target_line = change['target']
            mask = re.compile(r'"[^"\r\n]*"')
            if (lines[index] != source_line or
                    mask.sub('"<label>"', source_line) != mask.sub('"<label>"', target_line)):
                raise ValueError(f'Unexpected INI command change: {name}:{index + 1}')
            if FORMAT.findall(source_line) != FORMAT.findall(target_line):
                raise ValueError(f'Changed INI format arguments: {name}:{index + 1}')
            lines[index] = target_line
        (output / name).write_bytes(''.join(lines).encode('utf8'))
        ini_counts[name] = len(info['lines'])
    report = dict(version=spec['version'], display_fields=labels, previous_scripts=transferred,
                  newly_written_literals=patched_literals, ini_labels=ini_counts, source_sha256=digest(english),
                  output_sha256=digest(target), in_game_tested=False)
    (output / 'STATIC_VALIDATION.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf8')
    print(report)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('english', type=Path)
    parser.add_argument('previous_korean', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    build(args.english, args.previous_korean, args.output)
