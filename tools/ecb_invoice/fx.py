"""Generate an end-of-day EUR cost comparison from ECB reference rates."""
from datetime import date, datetime, timezone
from pathlib import Path
from decimal import Decimal
from urllib.request import urlopen
import xml.etree.ElementTree as ET

URL = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist-90d.xml"
OUT = Path("reports/fx-cost.md")


def report(raw, today):
    rows = {}
    for node in ET.fromstring(raw).iter():
        if "time" not in node.attrib:
            continue
        day = date.fromisoformat(node.attrib["time"])
        if day in rows or day > today:
            raise ValueError("Duplicate or future observation")
        rates = {}
        for child in node:
            code = child.get("currency")
            if code in ("GBP", "USD"):
                rate = Decimal(child.attrib["rate"])
                if code in rates or not rate.is_finite() or not Decimal("0.1") < rate < 10:
                    raise ValueError("Invalid exchange rate")
                rates[code] = rate
        if len(rates) != 2:
            raise ValueError("Incomplete observation")
        rows[day] = rates
    days = sorted(rows)
    if len(days) < 21 or (today - days[-1]).days > 6:
        raise ValueError("Short or stale ECB series")
    lines = ["# EUR cost of overseas invoices", "",
             f"ECB reference rates for {days[-1]}. Positive changes mean a higher euro cost.",
             "", "| Example invoice | EUR cost | vs " + str(days[-2]) + " | vs " + str(days[-21]) + " |",
             "|---|---:|---:|---:|"]
    for code in ("GBP", "USD"):
        now, prev, past = [Decimal(10000) / rows[days[i]][code] for i in (-1, -2, -21)]
        lines.append(f"| 10,000 {code} | €{now:,.2f} | €{now-prev:+,.2f} | €{now-past:+,.2f} |")
    lines += ["", "Illustrative invoices only. Divide the foreign amount by units per euro. "
              "Changes use unrounded costs over 1 and 20 published intervals. "
              "Excludes fees and spreads. Reference rates are informational.", "",
              f"[Source — European Central Bank]({URL})", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    with urlopen(URL, timeout=30) as response:
        raw = response.read(2000001)
    if len(raw) > 2000000:
        raise ValueError("Oversized response")
    body = report(raw, datetime.now(timezone.utc).date())
    if OUT.exists():
        previous = OUT.read_text(encoding="utf-8")
        if body.splitlines()[2] < previous.splitlines()[2]:
            raise ValueError("Refusing to roll back publication date")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(body, encoding="utf-8")
