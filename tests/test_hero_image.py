import os
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from screens.hero_image import (
    GOLF_HEADER_PATH,
    load_golf_header,
    render_golf_fallback,
    render_golf_header,
)


class HeroImageTests(unittest.TestCase):
    def test_asset_path_is_absolute_and_repository_relative(self):
        self.assertTrue(GOLF_HEADER_PATH.is_absolute())
        self.assertEqual(GOLF_HEADER_PATH.parent.name, "assets")
        self.assertEqual(GOLF_HEADER_PATH.name, "golf_header.jpg")

    def test_missing_or_unreadable_image_uses_fallback(self):
        with tempfile.TemporaryDirectory() as directory:
            missing_path = Path(directory) / "missing.jpg"
            self.assertIsNone(load_golf_header(missing_path))

            invalid_path = Path(directory) / "invalid.jpg"
            invalid_path.write_text("not an image", encoding="utf-8")
            self.assertIsNone(load_golf_header(invalid_path))

    def test_bundled_course_image_loads_from_its_repository_path(self):
        original_directory = Path.cwd()
        with tempfile.TemporaryDirectory() as directory:
            try:
                os.chdir(directory)
                image = load_golf_header()
            finally:
                os.chdir(original_directory)

        self.assertIsNotNone(image)
        assert image is not None
        self.assertEqual(image.size, (2000, 1330))

    def test_hero_image_covers_size_without_tint_and_rounds_only_top(self):
        source = Image.new("RGB", (20, 10), (200, 200, 200))

        rendered = render_golf_header(source, (100, 30))

        self.assertEqual(rendered.size, (100, 30))
        self.assertEqual(rendered.mode, "RGBA")
        self.assertEqual(rendered.getpixel((0, 0))[3], 0)
        self.assertEqual(rendered.getpixel((50, 15))[3], 255)
        self.assertEqual(rendered.getpixel((50, 15)), (200, 200, 200, 255))
        self.assertEqual(rendered.getpixel((0, 29))[3], 255)

    def test_fallback_rounds_only_top_corners(self):
        rendered = render_golf_fallback((100, 30), "#193D32", corner_radius=10)

        self.assertEqual(rendered.size, (100, 30))
        self.assertEqual(rendered.getpixel((0, 0))[3], 0)
        self.assertEqual(rendered.getpixel((50, 15)), (25, 61, 50, 255))
        self.assertEqual(rendered.getpixel((0, 29)), (25, 61, 50, 255))


if __name__ == "__main__":
    unittest.main()
