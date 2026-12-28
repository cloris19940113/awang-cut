from pathlib import Path
import tempfile,unittest
from scripts.package_local import validate

class Package(unittest.TestCase):
    def test_reject_unlisted(self):
        with self.assertRaises(ValueError):validate(Path.cwd(),'raw.mp4')
    def test_paths(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            for text in ('/'+'Users/'+'example/clip', 'C:'+'\\Users'+'\\test', 'sk-'+'x'*25):
                (root/'README.md').write_text(text)
                with self.assertRaises(ValueError):validate(root,'README.md')
