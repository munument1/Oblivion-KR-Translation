"""Apply the v1.2.6 script-message table to one hash-pinned published KR patch ZIP.

Only planned ESP subrecords and README_KO.txt change. script_message_literals
verifies every other byte, and any player text left in English is reported.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import script_message_literals as literals
from build_obcjk_overlay import records
from package_obcjk_unofficial import OMIT, PATCHES

README = 'README_KO.txt'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def remaining_english(path):
    found = set()
    for _, _, parts, _ in records(path):
        for field, value, _ in parts:
            if field != b'SCDA':
                continue
            for opcode, _, payload in literals.statements(value):
                if opcode in (literals.MESSAGE_BOX, literals.MESSAGE):
                    body, _, buttons, _ = literals.parse_message(payload, opcode)
                    found.update(literals.decode(raw) for raw in [body, *buttons])
    return sorted(t for t in found if t.strip() and not re.search('[가-힣]', t))


def update_readme(text, version, messages, labels):
    lines = text.split('\n')
    lines[0] = version + ('\r' if lines[0].endswith('\r') else '')
    text = '\n'.join(lines).replace('본편 한국어 설치기 v1.2.5 사용', '본편 한국어 설치기 v1.2.6 사용')
    text = text.replace('맞췄 호환판', '맞춘 호환판').replace('맞췄 뒤', '맞춘 뒤')
    return text.rstrip() + (
        f'\n\n\n{version} 스크립트 문구 한글화 (2026-12-24)\n'
        f'영어로 남아 있던 스크립트 팝업·선택지·알림 메시지 {messages}개를 번역했습니다.\n'
        + (f'계급명과 지도 표식 {labels}필드도 번역했습니다.\n' if labels else '')
        + '바뀐 문구와 그 길이 값 외의 게임 데이터와 실행 코드는 그대로입니다. 인게임 플레이는 확인하지 않았습니다.\n'
        '이번에도 생성형 AI를 번역에 사용했습니다.\n')


def refresh(source, output, patch, version, expected):
    if sha(source.read_bytes()) != expected:
        raise ValueError('Published baseline mismatch')
    table = literals.load()
    report = {'patch': patch, 'version': version, 'baseline_zip': source.name,
              'baseline_zip_sha256': expected, 'plugins': {}, 'gameplay_tested': False}
    with ZipFile(source) as old, tempfile.TemporaryDirectory() as folder:
        names = old.namelist()
        plugins = {n for n in names if n.lower().endswith('.esp')}
        if (old.testzip() or len(names) != len(set(names)) or plugins - {OMIT} != PATCHES[patch]
                or set(names) - plugins != {README}):
            raise ValueError(f'Unexpected {patch} archive contents: {names}')
        data = {}
        for name in sorted(plugins):
            path = Path(folder) / name
            path.write_bytes(old.read(name))
            result = literals.apply(path, path.with_suffix('.building'), table)
            left = remaining_english(path)
            unknown = sorted(set(left) - set(table['kept_english']))
            if unknown:
                raise ValueError(f'Untranslated player text in {name}: {unknown}')
            data[name] = path.read_bytes()
            report['plugins'][name] = {'input_sha256': sha(old.read(name)), **result, 'kept_english': left}
        messages = sum(p['messages'] for p in report['plugins'].values())
        labels = sum(p['labels'] for p in report['plugins'].values())
        if not messages:
            raise ValueError('No script messages were translated')
        report.update(messages=messages, labels=labels)
        data[README] = update_readme(old.read(README).decode('utf-8'), version, messages, labels).encode('utf-8')
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open('xb') as stream, ZipFile(stream, 'w', ZIP_DEFLATED, compresslevel=6) as new:
            for name in names:
                new.writestr(name, data[name])
        with ZipFile(output) as new:
            if new.testzip() or {n: new.read(n) for n in new.namelist()} != data:
                raise ValueError('Output archive verification failed')
    digest = sha(output.read_bytes())
    output.with_suffix('.zip.sha256').write_text(f'{digest}  {output.name}\n', encoding='ascii')
    report['output_zip'], report['output_zip_sha256'] = output.name, digest
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--patch', choices=PATCHES, required=True)
    parser.add_argument('--version', required=True, help='e.g. 3.5.9a-KR1.19')
    parser.add_argument('--sha256', required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    result = refresh(args.source, args.output, args.patch, args.version, args.sha256)
    args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(result['output_zip'], result['messages'], result['labels'], result['output_zip_sha256'])
