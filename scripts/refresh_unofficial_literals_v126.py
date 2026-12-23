"""Apply the v1.2.6 script-message table to one hash-pinned public KR patch ZIP.

Every archive member except the changed ESPs, README and SHA256SUMS is copied
unchanged. script_message_literals verifies each changed subrecord on readback.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import script_message_literals
from package_obcjk_unofficial import PATCHES


def sha(data):
    return hashlib.sha256(data).hexdigest()


def refresh(source, output, patch, version, expected):
    raw = source.read_bytes()
    if sha(raw) != expected:
        raise ValueError('Public baseline mismatch')
    table = script_message_literals.load()
    short = version.rsplit('-', 1)[1]
    report = {'patch': patch, 'version': version, 'baseline_zip': source.name,
              'baseline_zip_sha256': expected, 'plugins': {}, 'gameplay_tested': False}
    with ZipFile(source) as old, tempfile.TemporaryDirectory() as folder:
        if old.testzip():
            raise ValueError('Damaged baseline ZIP')
        names = old.namelist()
        plugins = sorted(n for n in names if n.lower().endswith('.esp'))
        if len(names) != len(set(names)) or set(plugins) != PATCHES[patch]:
            raise ValueError(f'Unexpected {patch} archive contents')
        data = {}
        for name in plugins:
            path = Path(folder) / name
            path.write_bytes(old.read(name))
            before = sha(old.read(name))
            result = script_message_literals.apply(path, path.with_suffix('.building'), table)
            data[name] = path.read_bytes()
            report['plugins'][name] = {'input_sha256': before, **result}
        messages = sum(p['messages'] for p in report['plugins'].values())
        labels = sum(p['labels'] for p in report['plugins'].values())
        if not messages:
            raise ValueError('No script messages were translated')
        report.update(messages=messages, labels=labels)
        summary = (f'스크립트 팝업·선택지·알림 메시지 {messages}개를 한국어로 바꿨습니다.'
                   + (f' 계급명·지도 표식 {labels}필드도 번역했습니다.' if labels else '')
                   + ' 대사·책 등 기존 번역과 게임 동작 코드는 그대로입니다.'
                   ' 본편 설치기 v1.2.6과 함께 교체하세요. 실제 게임 플레이는 아직 테스트하지 않았습니다.')
        heading, _, rest = old.read('README_KR.md').decode('utf-8').partition('\n')
        data['README_KR.md'] = f'{heading}\n\n## 2026-12-24 스크립트 문구 한글화 ({version})\n\n{summary}\n{rest}'.encode('utf-8')
        data['SHA256SUMS.txt'] = ''.join(
            f"{report['plugins'][n]['output_sha256']}  {n}\n" for n in plugins).encode('utf-8')
        data[f'{short}-verification.json'] = (
            json.dumps(report, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
        if f'{short}-verification.json' in names:
            raise ValueError('Baseline already contains this version')
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open('xb') as stream, ZipFile(stream, 'w', ZIP_DEFLATED, compresslevel=6) as new:
            for name in names + [n for n in data if n not in names]:
                new.writestr(name, data[name] if name in data else old.read(name))
        with ZipFile(output) as new:
            if new.testzip():
                raise ValueError('ZIP integrity check failed')
            for name in new.namelist():
                if new.read(name) != (data[name] if name in data else old.read(name)):
                    raise ValueError(f'Archive member mismatch: {name}')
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
