import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image


class BrandCliTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        source = Path(__file__).resolve().parents[2]
        shutil.copytree(source / '.github/workflows', self.root / '.github/workflows')
        shutil.copytree(source / '.mycustom', self.root / '.mycustom',
                        ignore=shutil.ignore_patterns('.venv', '__pycache__'))
        self.brands = self.root / '.mycustom/brands'
        self.icon = self.root / 'test image.ico'
        # Keep the real icon directory intact while making the fixture distinct.
        self.icon.write_bytes((self.brands / 'js/app.ico').read_bytes() + b'test')

    def cli(self, *answers):
        result = subprocess.run([sys.executable, '-X', 'utf8', '.mycustom/run-me-all-in-one.py'],
                                input='\n'.join([*map(str, answers), '0', '']), cwd=self.root,
                                encoding='utf-8', capture_output=True, check=True)
        return result.stdout

    def test_create_and_edit(self):
        folder = self.brands / 'test-orbit'
        config = folder / 'product-overrides.json'
        output = self.cli(2, 'test-orbit', '', self.icon, 'y')
        self.assertIn('已保存', output)
        original = json.loads(config.read_bytes())
        self.assertEqual(original['applicationName'], 'vscodium-test-orbit')
        output = self.cli(3, 'test-orbit', 'orbit-studio', 'orbit', '.orbit', 'y', 5)
        self.assertIn('检查通过', output)
        updated = json.loads(config.read_bytes())
        self.assertEqual(updated['win32AppId'], original['win32AppId'])
        self.assertEqual(updated['urlProtocol'], 'orbit')
        self.assertEqual(updated['dataFolderName'], '.orbit')
        workflow = self.root / '.github/workflows/ci-build-windows-myapp-test-orbit.yml'
        self.assertIn('  BINARY_NAME: orbit-studio', workflow.read_text(encoding='utf-8'))

    def test_icon_and_cancel(self):
        target = self.brands / 'js/app.ico'
        original = target.read_bytes()
        self.cli(4, 'js', self.icon, 'n')
        self.assertEqual(target.read_bytes(), original)
        self.assertIn('已保存', self.cli(4, 'js', self.icon, 'y'))
        self.assertEqual(target.read_bytes(), self.icon.read_bytes())
        self.icon.write_bytes(b'invalid')
        self.assertIn('验证失败', self.cli(4, 'js', self.icon))
        self.assertEqual(target.read_bytes(), original + b'test')

    def test_png_create_and_replace(self):
        source = self.root / 'wide logo.PNG'
        Image.new('RGBA', (512, 256), (255, 0, 0, 128)).save(source)
        original = source.read_bytes()
        output = self.cli(2, 'png-test', '', source, 'y')
        self.assertIn('已保存', output)
        target = self.brands / 'png-test/app.ico'
        with Image.open(target) as ico:
            sizes = (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)
            self.assertEqual(ico.ico.sizes(), {(n, n) for n in sizes})
            for n in sizes:
                frame = ico.ico.getimage((n, n))
                self.assertEqual(frame.getpixel((n // 2, 0))[3], 0)
                self.assertEqual(frame.getpixel((n // 2, n // 2))[3], 128)
        self.assertEqual(source.read_bytes(), original)
        Image.new('RGB', (100, 100), 'blue').save(source)
        self.assertIn('已保存', self.cli(4, 'png-test', source, 'y'))
        with Image.open(target) as ico:
            self.assertEqual(ico.getpixel((128, 128)), (0, 0, 255, 255))

    def test_bad_png_and_rebuild(self):
        target = self.brands / 'js/app.ico'
        before = target.read_bytes()
        source = self.root / 'broken.png'
        source.write_bytes(b'not a PNG')
        self.assertIn('无法解码', self.cli(4, 'js', source))
        Image.new('RGBA', (256, 256)).save(source)
        self.assertIn('完全透明', self.cli(4, 'js', source))
        self.cli(6, 'js', 'n')
        self.assertEqual(target.read_bytes(), before)
        self.cli(6, 'js', 'y')
        with Image.open(target) as ico:
            self.assertEqual(len(ico.ico.sizes()), 10)

    def test_reject_collisions(self):
        self.assertIn('操作失败', self.cli(2, '../js'))
        self.assertIn('不会覆盖', self.cli(2, 'js', '', self.icon))
        self.assertIn('验证失败', self.cli(2, 'duplicate', '', self.brands / 'js/app.ico'))
        self.assertFalse((self.brands / 'duplicate').exists())


if __name__ == '__main__':
    unittest.main()
