import json
import re
import struct
import tempfile
import unittest
from pathlib import Path

from build_obcjk_overlay import records
from build_vanilla_overlay import encode_subrecord
from reviewed_dialogue import apply, load, text_hash


class ReviewedDialogueTests(unittest.TestCase):
    def test_exact_response_and_source_guards(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            original, baseline, scratch = [root / name for name in ('original', 'baseline', 'temp')]

            def record(first, second):
                body = b''.join(encode_subrecord(field, value) for field, value in
                                ((b'NAM1', first), (b'NEXT', b'not text'), (b'NAM1', second)))
                return struct.pack('<4sIIII', b'INFO', len(body), 0, 123, 0) + body

            original.write_bytes(record(b'First\0', b'Second\0'))
            baseline.write_bytes(record('첫째\0'.encode(), '둘째\0'.encode()))
            rows = {(123, 0): (text_hash('Wrong'), text_hash('첫째'), '오류'),
                    (123, 1): (text_hash('Second'), text_hash('둘째'), '둘째 수정')}
            result = apply(original, baseline, scratch, rows)
            self.assertEqual(result['applied'], 1)
            self.assertEqual(result['source_or_prior_mismatch'], 1)
            self.assertEqual(baseline.read_bytes(),
                             record('첫째\0'.encode(), '둘째 수정\0'.encode()))
            self.assertEqual(original.read_bytes(), record(b'First\0', b'Second\0'))

    def test_packaged_table_count_and_unique_entries(self):
        table = Path(__file__).resolve().parents[1] / 'reviewed_dialogue_v125.json'
        rows = load(table)
        self.assertEqual(sum(map(len, rows.values())), 19656)
        self.assertEqual(len(rows), 7)
