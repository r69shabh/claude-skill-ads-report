import argparse
import csv
import html
import re
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path


ENTITIES = {
    "Ad": ("ad name", "ad"),
    "Ad group": ("ad group name", "ad group", "ad set name", "ad set"),
    "Campaign": ("campaign name", "campaign"),
}
FIELDS = {
    "spend": ("amount spent", "cost", "spend"),
    "impressions": ("impressions",),
    "clicks": ("link clicks", "clicks", "clicks (all)"),
    "conversions": ("purchases", "conversions", "results"),
    "value": ("purchases conversion value", "purchase conversion value",
              "conv. value", "conversion value", "results value", "result value"),
}
CURRENCY_SUFFIX = re.compile(r"\s*\(([A-Z]{3})\)\s*$")
NUMBER = re.compile(r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]+)?")


@dataclass(frozen=True)
class Metrics:
    spend: Decimal
    impressions: Decimal
    clicks: Decimal
    conversions: Decimal
    value: Decimal

    def values(self):
        return (
            self.spend,
            ratio(self.value, self.spend),
            ratio(self.spend, self.conversions),
            ratio(self.clicks * 100, self.impressions),
        )


@dataclass
class Export:
    level: str
    click_column: str
    entities: dict[str, Metrics]

    def totals(self):
        return Metrics(*(sum((getattr(row, field) for row in self.entities.values()),
                             Decimal(0)) for field in FIELDS))


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def clean_header(header):
    return " ".join(CURRENCY_SUFFIX.sub("", header).casefold().split())


def column_index(headers, aliases):
    return next((headers.index(alias) for alias in aliases if alias in headers), None)


def read_export(path, currency):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, strict=True)
        for header in rows:
            # Google Ads exports can have a title and date range above the header.
            if len(header) < 2:
                continue
            columns = [clean_header(cell) for cell in header]
            for level, aliases in ENTITIES.items():
                entity_col = column_index(columns, aliases)
                if entity_col is not None:
                    return read_rows(path, rows, columns, header, level, entity_col, currency)
    raise ValueError(f"{path.name}: no Ad, Ad group, or Campaign header found.")


def read_rows(path, rows, columns, header, level, entity_col, currency):
    indexes = {}
    for field, aliases in FIELDS.items():
        index = column_index(columns, aliases)
        if index is None:
            raise ValueError(f"{path.name}: add a column for {field} ({', '.join(aliases)}).")
        if columns.count(columns[index]) > 1:
            raise ValueError(f"{path.name}: ambiguous {header[index]} column.")
        indexes[field] = index
        suffix = CURRENCY_SUFFIX.search(header[index])
        if suffix and suffix[1] != currency:
            raise ValueError(f"{path.name}: {header[index]} does not match --currency {currency}.")

    entities = {}
    for row in rows:
        if not any(cell.strip() for cell in row):
            continue
        location = f"{path.name}, line {rows.line_num}"
        if len(row) != len(header):
            raise ValueError(f"{location}: expected {len(header)} CSV columns, found {len(row)}.")
        name = " ".join(row[entity_col].split())
        label = name.casefold()
        if not name and any(cell.strip().casefold().startswith("total:") for cell in row):
            continue
        if label in {"total", "totals", "grand total", "account total"} or label.startswith("total:"):
            continue
        if not name:
            raise ValueError(f"{location}: missing {level.lower()} name. Remove unnamed summary rows.")
        if name in entities:
            raise ValueError(f"{location}: duplicate {level.lower()} name. Use unique names and no breakdowns.")
        values = []
        for index in indexes.values():
            value = row[index].strip()
            if not NUMBER.fullmatch(value):
                raise ValueError(f"{location}: {header[index]} must be a nonnegative number; use 0 for none.")
            values.append(Decimal(value.replace(",", "")))
        entities[name] = Metrics(*values)

    if not entities:
        raise ValueError(f"{path.name}: no performance rows found.")
    return Export(level, columns[indexes["clicks"]], entities)


def number(value, prefix="", suffix=""):
    return f"{prefix}{value:,.2f}{suffix}" if value is not None else "n/a"


def entity_name(name):
    escaped = html.escape(name)
    return re.sub(r"([\\|*_~\x60!\[\]])", r"\\\1", escaped)


def change(current, previous, is_rate):
    if current is None or previous is None:
        return "n/a"
    if is_rate:
        return f"{current - previous:+.2f} pp"
    if previous == 0:
        return "n/a"
    return f"{(current - previous) / previous * 100:+.1f}%"


def render(current, previous, currency):
    if previous and (previous.level, previous.click_column) != (current.level, current.click_column):
        raise ValueError("Periods must use the same reporting level and click column.")
    lines = ["# Weekly paid-media report", "",
             f"Currency: {currency} · Level: {current.level} · CTR basis: {current.click_column}", "",
             "| Metric | Current | Previous | WoW |", "| --- | ---: | ---: | ---: |"]
    metrics = (("Spend", f"{currency} ", ""), ("ROAS", "", "×"),
               ("CPA", f"{currency} ", ""), ("CTR", "", "%"))
    now = current.totals().values()
    before = previous.totals().values() if previous else (None,) * len(now)
    for (label, prefix, suffix), value, baseline in zip(metrics, now, before):
        delta = change(value, baseline, label == "CTR")
        lines.append(f"| {label} | {number(value, prefix, suffix)} | "
                     f"{number(baseline, prefix, suffix)} | {delta} |")

    if not previous:
        lines.extend(["", "No previous export supplied; week-over-week changes are unavailable."])
    lines.extend(["", "n/a = missing baseline, zero denominator, or zero relative-change baseline.",
                  "", f"## Top and bottom {current.level.lower()}s by ROAS", ""])

    ranked = sorted((row.value / row.spend, name) for name, row in current.entities.items()
                    if row.spend > 0)
    if ranked:
        best, best_name = ranked[-1]
        lines.append(f"- Top: {entity_name(best_name)} ({number(best, suffix='×')} ROAS)")
        if len(ranked) > 1:
            worst, worst_name = ranked[0]
            lines.append(f"- Bottom: {entity_name(worst_name)} ({number(worst, suffix='×')} ROAS)")
        else:
            lines.append("- Bottom: n/a (only one entity with spend)")
    else:
        lines.append("- Top and bottom: n/a (no entities with spend)")

    if len(ranked) > 1 and ranked[-1][0] > ranked[0][0]:
        first = f"Check conversion volume and margin on {entity_name(best_name)} before testing a small budget increase."
        second = f"Review targeting, creative, and tracking on {entity_name(worst_name)} before changing spend."
    else:
        first = "Hold off on reallocating budget until more comparable performance data is available."
        second = "Audit conversion tracking and confirm the recorded value matches the selected conversion event."
    third = ("Compare against the same date range length and attribution settings again next week."
             if previous else "Export the previous period with the same settings to establish a baseline.")
    lines.extend(["", "## Three recommended actions", "", f"1. {first}", f"2. {second}", f"3. {third}"])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Generate a Markdown report from one or two ad exports.")
    parser.add_argument("current", type=Path)
    parser.add_argument("--previous", type=Path)
    parser.add_argument("--currency", type=str.upper, required=True, help="Account currency, e.g. USD")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Z]{3}", args.currency):
        parser.error("--currency must be a three-letter code (e.g. USD).")
    try:
        current = read_export(args.current, args.currency)
        previous = read_export(args.previous, args.currency) if args.previous else None
        print(render(current, previous, args.currency))
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
