import unittest
from datetime import date
from fx import report

today = date(2026, 1, 21)
data = "<root>" + "".join(
    f'<Cube time="2026-01-{i:02}"><Cube currency="USD" rate="{1 if i==21 else 2}"/><Cube currency="GBP" rate="0.8"/></Cube>'
    for i in range(1, 22)) + "</root>"


class Tests(unittest.TestCase):
    def test_cost(self):
        result = report(data, today)
        self.assertIn("€10,000.00 | €+5,000.00", result)
        self.assertIn("€12,500.00 | €+0.00", result)

    def test_stable(self):
        self.assertEqual(report(data, today), report(data, date(2026, 1, 22)))

    def test_invalid(self):
        for bad in [data.replace("USD", "CAD"), data.replace("0.8", "0"),
                    data.replace("01-21", "01-20"), data.replace("01-21", "01-22"), "<root/>"]:
            with self.assertRaises(ValueError):
                report(bad, today)

    def test_stale(self):
        with self.assertRaises(ValueError):
            report(data, date(2026, 2, 1))
