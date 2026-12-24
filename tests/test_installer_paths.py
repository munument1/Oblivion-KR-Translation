"""Windows path handling and same-volume validation for the release installer."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from build_obcjk_release import replacement_workspace

ROOT = Path(__file__).resolve().parents[1]


class ReplacementTests(unittest.TestCase):
    @unittest.skipUnless(os.name == 'nt' and os.getenv('GITHUB_ACTIONS'), 'Windows runner')
    def test_other_volume(self):
        # Hosted Windows workers normally have both a system and a build drive.
        default = Path(tempfile.gettempdir()).drive.upper()
        other = 'C:/' if default != 'C:' else 'D:/'
        if not Path(other).is_dir():
            self.skipTest('No secondary drive')
        with tempfile.TemporaryDirectory(dir=other) as tmp:
            output = Path(tmp)
            with replacement_workspace(output) as work:
                stage = Path(work) / 'test.esp'
                self.assertNotEqual(stage.drive.upper(), default)
                stage.write_bytes(b'new')
                target = output / stage.name
                target.write_bytes(b'old')
                stage.replace(target)
                self.assertEqual(target.read_bytes(), b'new')

    def test_replace_and_cleanup(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / 'output'
            output.mkdir()
            target = output / 'Oblivion.esm'
            target.write_bytes(b'old')
            with replacement_workspace(output) as work:
                stage = Path(work) / target.name
                self.assertEqual(stage.parent.parent, output)
                stage.write_bytes(b'new')
                stage.replace(target)
            self.assertEqual(target.read_bytes(), b'new')
            self.assertFalse(stage.parent.exists())


@unittest.skipUnless(os.name == 'nt', 'Windows batch launcher')
class LauncherTests(unittest.TestCase):
    def test_data_prompt_and_arguments(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = root / 'Steam Library (x86) & Games!' / 'Data'
            data.mkdir(parents=True)
            (data / 'Oblivion.esm').touch()
            (root / 'OblivionKRBuilder.exe').touch()
            # Capture the real argument vector without installing fonts or editing INI.
            (root / 'capture.py').write_text(
                'import json,sys\nopen("args.json","w").write(json.dumps(sys.argv[1:]))\n')
            bat = (ROOT / 'install.bat').read_text(encoding='utf8')
            bat = bat.replace('"!BUILDER!" --data-dir', '"!PYTHON_EXE!" capture.py --data-dir')
            (root / 'check.bat').write_text(bat, encoding='utf8')
            result = root / 'args.json'
            ini = root / 'Test profile.ini'
            for entry, via_arg in [(str(data), False), (str(data)+'\\', False),
                                   ('  "'+str(data)+'\\"  ', False),
                                   (str(data)+'// ', False), (str(data)+'\\', True),
                                   ('missing', False), ('   ', False)]:
                with self.subTest(entry=entry, via_arg=via_arg):
                    result.unlink(missing_ok=True)
                    if via_arg:
                        ini.touch()
                    cmd = 'check.bat "{}" "{}"'.format(entry if via_arg else '', ini)
                    r = subprocess.run('cmd.exe /d /v:off /c '+cmd, cwd=root,
                        env={**os.environ, 'PYTHON_EXE': sys.executable},
                        input=((entry if not via_arg else '')+'\r\nx\r\n').encode(),
                        capture_output=True, timeout=15)
                    if entry in ('missing', '   '):
                        self.assertNotEqual(r.returncode, 0)
                        self.assertFalse(result.exists())
                        continue
                    self.assertEqual(r.returncode, 0, (r.stdout, r.stderr))
                    expected = ['--data-dir', str(data), '--output',
                                str(root / 'output/Oblivion_KR_Mod')]
                    if ini.exists():
                        expected += ['--ini', str(ini)]
                    self.assertEqual(json.loads(result.read_text()),
                                     expected + ['--video-subtitles', 'off'])
