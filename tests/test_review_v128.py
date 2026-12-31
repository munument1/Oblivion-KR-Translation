import json
import unittest
from pathlib import Path
from unittest.mock import patch
import reviewed_v128 as review

class ReviewTests(unittest.TestCase):
    def test_scope(self):
        rows=json.loads(Path(review.__file__).with_name('reviewed_v128.json').read_bytes())
        self.assertEqual(len(rows),239)
        self.assertEqual(sorted(v[1] for k,v in rows.items() if '000135B4.' in k),[35,35,40,40,45,50,70])
        for ref,(_,stage,_,_,text) in rows.items():
            if '000135B4.' in ref and stage==35:
                self.assertNotIn('파괴',text)
                self.assertIn('찾아내야',text)
            if '000135B4.' in ref and stage==50:
                self.assertIn('패스월 중심부',text)
    def test_reject_drift(self):
        # No changes are allowed if a source record or prior translation has changed.
        field=(b'INFO',0x01002908,2)
        original={field:(0,-1,b'Other line\0')}
        current={field:(0,-1,b'Other translation\0')}
        with patch.object(review,'collect',side_effect=[original,current]),patch.object(review,'sha256_file',return_value='test'),patch.object(review,'write') as write:
            report=review.apply(Path('orig'),Path('Knights.esp'),Path('tmp'))
            self.assertEqual(len(report['skipped']), 9)
            self.assertEqual(report['applied'],0)
            write.assert_not_called()


