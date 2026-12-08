import unittest
from datetime import date

from screens.date_format import format_round_date, parse_round_date, today_round_date


class RoundDateFormatTests(unittest.TestCase):
    def test_parse_supported_formats_to_iso(self):
        self.assertEqual(parse_round_date("12/12/26"), "2026-12-12")

    def test_two_digit_years_map_to_2000_through_2099(self):
        self.assertEqual(parse_round_date("01/02/00"), "2000-01-02")
        self.assertEqual(parse_round_date("12/31/99"), "2099-12-31")

    def test_only_zero_padded_two_digit_dates_are_accepted(self):
        for value in ("11/07/2026", "2026-11-07", "1/02/26", "11/7/26"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_round_date(value)

    def test_calendar_validation_including_leap_years(self):
        self.assertEqual(parse_round_date("02/29/00"), "2000-02-29")
        for value in ("02/29/01", "02/30/26", "13/01/26", "1/02/26", "12/12/202"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_round_date(value)

    def test_format_stored_iso_date_for_display(self):
        self.assertEqual(format_round_date("2026-11-07"), "11/07/26")

    def test_today_date_uses_the_user_facing_format(self):
        self.assertEqual(today_round_date(), date.today().strftime("%m/%d/%y"))


if __name__ == "__main__":
    unittest.main()
