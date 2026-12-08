import re
import unittest

from screens.chart_utils import build_time_series_layout, draw_time_series_chart


class RecordingCanvas:
    def __init__(self, width=360, height=220):
        self.width = width
        self.height = height
        self.text = []

    def delete(self, *_):
        self.text.clear()

    def winfo_width(self):
        return self.width

    def winfo_height(self):
        return self.height

    def create_text(self, x, y, **options):
        options["x"] = x
        options["y"] = y
        self.text.append(options)

    def create_line(self, *_args, **_options):
        pass

    def create_polygon(self, *_args, **_options):
        pass

    def create_oval(self, *_args, **_options):
        pass


class ChartFormattingTests(unittest.TestCase):
    def test_layout_reserves_plot_margins_and_uses_five_ticks(self):
        layout = build_time_series_layout(
            [4.8, 5.2, 4.9, 5.1],
            width=360,
            height=220,
        )

        self.assertEqual(len(layout.ticks), 5)
        self.assertEqual(len(set(f"{tick:.{layout.tick_digits}f}" for tick in layout.ticks)), 5)
        self.assertGreater(layout.plot_left, 50)
        self.assertGreater(layout.width - layout.plot_right, 30)
        self.assertGreater(layout.plot_top, 25)
        self.assertGreater(layout.height - layout.plot_bottom, 45)
        self.assertGreater(layout.point_xs[0], layout.plot_left)
        self.assertLess(layout.point_xs[-1], layout.plot_right)

    def test_chart_keeps_dates_chronological_and_inside_canvas(self):
        observations = [
            {
                "round_date": f"2026-10-{day:02d}",
                "value": 4.5 + day / 100,
            }
            for day in range(1, 21)
        ]
        canvas = RecordingCanvas()

        draw_time_series_chart(canvas, observations, "strokes/hole")

        date_labels = [
            item
            for item in canvas.text
            if re.fullmatch(r"10/\d{2}/26", item.get("text", ""))
        ]
        labels = [item["text"] for item in date_labels]
        self.assertLess(len(labels), len(observations))
        self.assertEqual(labels, sorted(labels))
        self.assertEqual(labels[0], "10/01/26")
        self.assertEqual(labels[-1], "10/20/26")
        self.assertTrue(
            all(28 <= item["x"] <= canvas.width - 28 for item in date_labels)
        )
        self.assertTrue(all(item["y"] < canvas.height for item in date_labels))

    def test_single_and_identical_values_have_headroom(self):
        layout = build_time_series_layout([5.0], width=320, height=210)
        point_y = layout.plot_bottom - (
            (5.0 - layout.low)
            * (layout.plot_bottom - layout.plot_top)
            / (layout.high - layout.low)
        )

        self.assertGreater(point_y, layout.plot_top)
        self.assertLess(point_y, layout.plot_bottom)
        self.assertEqual(len(layout.point_xs), 1)


if __name__ == "__main__":
    unittest.main()
