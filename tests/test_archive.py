"""Workshop-style file entries have deterministic content and portable metadata."""
import hashlib
import io
import os
from pathlib import Path
import tempfile
import unittest
import zipfile

from runtime.archive import write_zip


class Archive(unittest.TestCase):
    def test_fake_library_in_different_folders(self):
        with tempfile.TemporaryDirectory() as temporary:
            hashes = []
            for folder, timestamp in (('first', 946684800), ('second', 1700000000)):
                root = Path(temporary) / folder
                root.mkdir()
                for name in ('model.sc', 'generator.toml'):
                    path = root / name
                    path.write_bytes(b'fake library fixture')
                    os.utime(path, (timestamp, timestamp))
                buffer = io.BytesIO()
                files = {'test-part/' + p.name: p.read_bytes() for p in root.iterdir()}
                if folder == 'second':
                    files = dict(reversed(list(files.items())))
                write_zip(buffer, files, 946684800)
                hashes.append(hashlib.sha256(buffer.getvalue()).hexdigest())
                with zipfile.ZipFile(buffer) as archive:
                    self.assertEqual(archive.namelist(), sorted(files))
                    for info in archive.infolist():
                        self.assertEqual(info.external_attr, 0o100644 << 16)
                        self.assertEqual(info.compress_type, zipfile.ZIP_DEFLATED)
                        self.assertEqual(info.create_system, 3)
                        self.assertEqual(info.date_time, (2000, 1, 1, 0, 0, 0))
            self.assertEqual(*hashes)
