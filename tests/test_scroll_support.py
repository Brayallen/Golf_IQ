import unittest

from screens.theme import wheel_scroll_units


class ScrollWheelNormalizationTests(unittest.TestCase):
    def test_windows_wheel_speed_is_bounded_and_directional(self):
        self.assertEqual(wheel_scroll_units(platform="win32", delta=120), -3)
        self.assertEqual(wheel_scroll_units(platform="win32", delta=-120), 3)
        self.assertEqual(wheel_scroll_units(platform="win32", delta=1200), -3)

    def test_macos_trackpad_delta_scrolls_naturally_with_a_speed_cap(self):
        self.assertEqual(wheel_scroll_units(platform="darwin", delta=1), -1)
        self.assertEqual(wheel_scroll_units(platform="darwin", delta=-2), 2)
        self.assertEqual(wheel_scroll_units(platform="darwin", delta=8), -3)

    def test_linux_wheel_buttons_scroll_one_unit(self):
        self.assertEqual(wheel_scroll_units(platform="linux", button=4), -1)
        self.assertEqual(wheel_scroll_units(platform="linux", button=5), 1)


if __name__ == "__main__":
    unittest.main()
