import struct
import tempfile
import unittest
from pathlib import Path

import script_message_literals as literals
from build_obcjk_overlay import records
from build_vanilla_overlay import encode_subrecord

HEAVY = 'The Gauntlets are too heavy to move.'


def statement(opcode, payload=b'', prefix=b''):
    return prefix + struct.pack('<HH', opcode, len(payload)) + payload


def text(value):
    return struct.pack('<HH', 1, len(value)) + value


def script(body=HEAVY.encode(), button=b'OK', extra=b''):
    """Synthetic bytecode; no original game script is stored in the repository."""
    box = statement(0x1000, text(body) + struct.pack('<HH', 0, 1) + text(button))
    note = statement(0x1059, text(b'Life %.0f') + struct.pack('<H', 1) + b'r\x02\x00f\x01\x00'
                     + struct.pack('<I', 10))
    inner = (statement(0x16, struct.pack('<HH', 2, 1) + b'1') + box
             + statement(0x1005, b'\x01\x00', struct.pack('<HH', 0x1C, 3)) + statement(0x19)
             + note + extra + statement(0x11))
    return statement(0x1D) + statement(0x10, struct.pack('<HI', 2, len(inner))) + inner


class ScriptMessageLiteralTests(unittest.TestCase):
    def setUp(self):
        self.table = {'bodies': {HEAVY: '손목받이가 너무 무겁습니다.', 'Life %.0f': '생명 %.0f'},
                      'buttons': {'OK': '확인', 'No': '아니요'},
                      'labels': [['T.esp', 'FACT', '00000009', 'MNAM', 'Primate', '수석 사제']]}
        self.source = f'if x\r\n\tMessageBox "{HEAVY}", "OK"\r\n; "OK" stays\r\nendif\r\nmessage "Life %.0f", n, 10\r\n'.encode()

    def plugin(self, folder, code=None, source=None, size=None):
        code = script() if code is None else code
        body = (encode_subrecord(b'EDID', b'T\0')
                + encode_subrecord(b'SCHR', struct.pack('<IIIII', 0, 1, len(code) if size is None else size, 7, 0))
                + encode_subrecord(b'SCDA', code) + encode_subrecord(b'SCTX', source or self.source)
                + encode_subrecord(b'SCRO', b'\x14\0\0\0'))
        fact = encode_subrecord(b'EDID', b'F\0') + encode_subrecord(b'MNAM', b'Primate\0')
        data = b''
        for kind, fid, raw in ((b'SCPT', 8, body), (b'FACT', 9, fact), (b'FACT', 10, fact)):
            record = struct.pack('<4sIIII', kind, len(raw), 0, fid, 5) + raw
            data += struct.pack('<4sI4sII', b'GRUP', 20 + len(record), kind, 0, 0) + record
        path = Path(folder) / 'T.esp'
        path.write_bytes(data)
        return path

    def test_lengths_follow_longer_and_shorter_text(self):
        for korean in ('짧음', '가' * 150):
            self.table['bodies'][HEAVY] = korean
            new, changed, count = literals.translate_code(script(), self.table)
            self.assertEqual(count, 2)
            self.assertEqual(changed[b'OK'].decode(), '확인')
            items = literals.statements(new)
            begin = len(literals.encode(items[:1])) + 4 + len(items[1][2])
            self.assertEqual(struct.unpack_from('<I', items[1][2], 2)[0], len(new) - begin)
            self.assertEqual(items[2][2], struct.pack('<HH', 2, 1) + b'1')
            literals.verify_code(script(), new, self.table)

    def test_variables_and_display_time_are_preserved(self):
        new, _, _ = literals.translate_code(script(), self.table)
        note = next(p for op, _, p in literals.statements(new) if op == 0x1059)
        body, variables, buttons, tail = literals.parse_message(note, 0x1059)
        self.assertEqual((body.decode(), variables, buttons, tail),
                         ('생명 %.0f', b'\x01\x00r\x02\x00f\x01\x00', [], b'\x0a\0\0\0'))

    def test_verifier_rejects_unreviewed_changes(self):
        new, _, _ = literals.translate_code(script(), self.table)
        for bad in (new.replace('확인'.encode(), '취소'.encode()), new.replace(b'f\x01\x00', b'f\x02\x00'),
                    new.replace(b'\x05\x10\x02\x00\x01', b'\x05\x10\x02\x00\x07')):
            self.assertNotEqual(bad, new)
            with self.assertRaises(ValueError):
                literals.verify_code(script(), bad, self.table)

    def test_unknown_layout_is_rejected(self):
        with self.assertRaises(ValueError):
            literals.translate_code(script(extra=statement(0x1059, text(b'x') + b'\0\0')), self.table)
        with self.assertRaises(ValueError):
            literals.translate_code(script()[:-1], self.table)

    def test_plugin_updates_header_source_and_exact_labels_only(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self.plugin(folder)
            before = list(records(path))
            report = literals.apply(path, Path(folder) / 'tmp', self.table)
            self.assertEqual((report['scripts'], report['messages'], report['labels']), (1, 2, 1))
            after = list(records(path))
            fields = {k: v for k, v, _ in after[0][2]}
            self.assertEqual(struct.unpack('<IIIII', fields[b'SCHR']), (0, 1, len(fields[b'SCDA']), 7, 0))
            self.assertIn('MessageBox "손목받이가 너무 무겁습니다.", "확인"', fields[b'SCTX'].decode())
            self.assertIn('; "OK" stays', fields[b'SCTX'].decode())
            self.assertEqual(fields[b'SCRO'], b'\x14\0\0\0')
            self.assertEqual(after[1][2][1][1].decode(), '수석 사제\0')
            self.assertEqual(before[2], after[2])
            again = literals.apply(path, Path(folder) / 'tmp', self.table)
            self.assertEqual((again['scripts'], again['labels']), (0, 0))

    def test_wrong_compiled_size_or_missing_source_text_stops_the_build(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                literals.plan(self.plugin(folder, size=1), self.table, 'T.esp')
            with self.assertRaises(ValueError):
                literals.plan(self.plugin(folder, source=b'message "Other"'), self.table, 'T.esp')

    def test_release_table_covers_the_report(self):
        table = literals.load()
        self.assertIn('무거워', table['bodies'][HEAVY])
        self.assertEqual((table['buttons']['Yes'], table['buttons']['No']), ('예', '아니요'))
        self.assertFalse(set(table['kept_english']) & set(table['bodies']))
        names = {row[4]: row[5] for row in table['labels'] if row[1] == 'REFR'}
        self.assertEqual(set(names), {'Anvil Docks', 'Two Decker Camp', 'Red Lane Camp'})
        self.assertTrue(all(any('가' <= c <= '힣' for c in v)
                            for k in ('bodies', 'buttons') for v in table[k].values()))


if __name__ == '__main__':
    unittest.main()
