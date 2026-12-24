"""The packed designs keep everything but the colors of their preview picture (runtime/design_picture.py)."""
import hashlib, io, json, struct, unittest, zipfile, zlib
from pathlib import Path
from unittest import mock

from runtime import design_picture as dp

ROOT = Path(__file__).resolve().parent.parent
DATE = (2026, 12, 24, 8, 0, 0)


def chunk(name, data):
    return struct.pack('>I', len(data)) + name + data + struct.pack('>I', zlib.crc32(name + data))


def picture(shadow=b'footprint'):
    """512 x 384 with transparent, half transparent and shaded pixels: far more than 256 colors."""
    from PIL import Image
    image = Image.new('RGBA', (512, 384))
    image.putdata([(x // 2, y // 2, (x * y) % 251, 0 if x < 60 else 128 if x < 80 else 255) for y in range(384) for x in range(512)])
    out = io.BytesIO(); image.save(out, 'PNG')
    png = out.getvalue()
    return png[:-12] + (chunk(b'scSh', shadow) if shadow else b'') + png[-12:]


def design(png, payload=None, extra=()):
    """The parts of a saved design, in SolidCraft's order, stored and deflated as it does."""
    document = b'{"history": ["extrude"]}' * 50
    key = {'app': '0.57.0', 'document': hashlib.sha256(document).hexdigest(), 'format': 'solidcraft-thumbnail/2',
           'payload': payload or hashlib.sha256(png).hexdigest()}
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w') as z:
        for name, data, how in (('blobs/ab.records', b'records' * 99, 8), ('document.json', document, 8), ('container.json', b'{}', 0),
                                ('cache/bodies.bin', bytes(range(256)) * 9, 8), (dp.KEY, json.dumps(key).encode(), 0), (dp.PICTURE, png, 0)):
            info = zipfile.ZipInfo(name, DATE); info.compress_type = how
            z.writestr(info, data)
    return out.getvalue()


def parts(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        return [(i.filename, i.compress_type, i.date_time) for i in z.infolist()], {n: z.read(n) for n in z.namelist()}


@unittest.skipUnless(dp.available(), 'needs Pillow')
class SmallPicture(unittest.TestCase):
    def setUp(self):
        self.png = picture()
        self.before = design(self.png)
        self.after = dp.compact(self.before)

    def test_only_the_picture_and_its_key_change(self):
        (order, old), (order2, new) = parts(self.before), parts(self.after)
        self.assertEqual(order, order2)
        self.assertEqual({n for n in old if old[n] != new[n]}, {dp.PICTURE, dp.KEY})
        self.assertLess(len(self.after), len(self.before))

    def test_the_key_names_the_new_picture_and_keeps_the_rest(self):
        old, new = (json.loads(parts(d)[1][dp.KEY]) for d in (self.before, self.after))
        self.assertEqual(new.pop('payload'), hashlib.sha256(parts(self.after)[1][dp.PICTURE]).hexdigest())
        old.pop('payload')
        self.assertEqual(old, new)

    def test_the_picture_keeps_its_size_its_transparency_and_nearly_its_colors(self):
        from PIL import Image
        small = parts(self.after)[1][dp.PICTURE]
        self.assertEqual(small[:24], self.png[:24])                 # signature, header chunk, width and height: what SolidCraft checks
        self.assertLessEqual(len(small), 512 * 1024)
        a, b = (Image.open(io.BytesIO(p)).convert('RGBA') for p in (self.png, small))
        for x, alpha in ((10, 0), (300, 255)):
            self.assertEqual((a.getpixel((x, 200))[3], b.getpixel((x, 200))[3]), (alpha, alpha))
        worst = max(abs(p - q) for p, q in zip(a.getpixel((300, 200)), b.getpixel((300, 200))))
        self.assertLess(worst, 48)

    def test_a_softly_shaded_face_shows_no_bands(self):
        """As many shades as SolidCraft draws on a round face, with a soft outline: no pixel moves by more than 3 of 255 steps."""
        from PIL import Image
        shades = [(90 + k // 9, 95 + k // 8, 104 + k // 7, 255) for k in range(700)]
        image = Image.new('RGBA', (512, 384))
        image.putdata([(0, 0, 0, 0) if x < 20 else (40, 44, 52, x) if x < 60 else shades[(x + y) % 700] for y in range(384) for x in range(512)])
        small = dp.palette_picture(image).convert('RGBA')
        worst = max(max(abs(p - q) for p, q in zip(a, b)) for a, b in zip(image.getdata(), small.getdata()) if a[3] == 255)
        self.assertLessEqual(worst, 3)
        self.assertEqual({p[3] for p in small.getdata() if p[3] in (0, 255)}, {0, 255})

    def test_the_shadow_stays_the_last_chunk_before_the_end(self):
        got = list(dp.chunks(parts(self.after)[1][dp.PICTURE]))
        self.assertEqual([n for n, _ in got[-2:]], [b'scSh', b'IEND'])
        self.assertEqual(got[-2][1], b'footprint')
        self.assertNotIn(b'scSh', [n for n, _ in dp.chunks(dp.with_palette(picture(shadow=None)))])

    def test_the_same_design_gives_the_same_bytes_and_a_second_pass_changes_nothing(self):
        self.assertEqual(dp.compact(self.before), self.after)
        self.assertEqual(dp.compact(self.after), self.after)

    def test_a_design_it_does_not_understand_stays_as_it_is(self):
        no_picture = io.BytesIO()
        with zipfile.ZipFile(no_picture, 'w') as z:
            z.writestr('document.json', b'{}')
        for data in (b'fake library fixture', no_picture.getvalue(), design(self.png, payload='0' * 64)):
            self.assertEqual(dp.compact(data), data)


class WithoutPillow(unittest.TestCase):
    def test_a_design_is_packed_as_saved(self):
        with mock.patch.object(dp, 'available', return_value=False):
            self.assertEqual(dp.compact(b'anything'), b'anything')

    def test_the_release_installs_it(self):
        self.assertIn('pip install pillow==', (ROOT / '.github/workflows/release.yml').read_text())


if __name__ == '__main__':
    unittest.main()
