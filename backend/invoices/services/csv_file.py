"""Reads the uploaded CSV file.

If the whole file is unusable we stop here with FileProblem, and no preview is shown.
If only one row is broken, that row gets a "problem" and the other rows continue.
"""
import csv
import io
from dataclasses import dataclass

from .cleaning import clean_text

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB
MAX_ROWS = 10_000

COLUMNS = [
    "invoice_no",
    "customer_name",
    "phone",
    "email",
    "invoice_date",
    "amount",
    "payment_method",
    "status",
]


class FileProblem(Exception):
    """The whole file cannot be used. The message is shown to the admin."""


@dataclass
class CsvRow:
    number: int  # the same number as in the spreadsheet: the header is row 1
    cells: list  # the original text of the row, exactly as it was
    values: dict  # column name -> original text
    problem: str = ""  # filled in when the row has the wrong number of columns


@dataclass
class CsvFile:
    header: list  # the original column names, exactly as they were
    rows: list
    empty_lines: int
    extra_columns: list  # columns we do not know. We keep them, but we do not import them.


def read_csv_file(file_name, data):
    """Turn the bytes of an uploaded file into rows."""
    if len(data) > MAX_FILE_SIZE:
        raise FileProblem("This file is too big. The limit is 5 MB.")
    if not file_name.lower().endswith(".csv"):
        raise FileProblem("This file is not a CSV.")

    lines, empty_lines = split_into_lines(decode(data))
    if not lines:
        raise FileProblem("This file is empty.")

    _, header = lines[0]
    columns = [clean_text(name).lower() for name in header]
    check_columns(columns)
    if len(lines) == 1:
        raise FileProblem("This file has column names but no invoices.")

    return CsvFile(
        header=header,
        rows=[make_row(number, cells, columns) for number, cells in lines[1:]],
        empty_lines=empty_lines,
        extra_columns=[name or "(no name)" for name in columns if name not in COLUMNS],
    )


def decode(data):
    """Turn bytes into text. Excel on Windows often saves CSV files as Windows-1252."""
    for encoding in ("utf-8-sig", "cp1252"):  # utf-8-sig reads UTF-8 with and without BOM
        try:
            text = data.decode(encoding)
        except UnicodeDecodeError:
            continue
        # Pictures and Excel files contain the character NUL. A text file never does.
        if "\x00" not in text:
            return text
    raise FileProblem("This file is not a CSV.")


def split_into_lines(text):
    """Return the filled lines as (row number, cells), and count the empty lines.

    Empty lines still get a number, so our row numbers stay the same as in the spreadsheet.
    """
    lines = []
    empty_lines = 0
    number = 0
    # strict=True stops at a quote mark that is never closed. Without it, Python would silently
    # put all the next rows into one cell, and those invoices would be lost.
    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    try:
        for number, cells in enumerate(reader, start=1):
            if not any(cell.strip() for cell in cells):
                empty_lines += 1
                continue
            lines.append((number, cells))
            if len(lines) > MAX_ROWS + 1:  # + 1 for the header
                raise FileProblem(f"This file has too many rows. The limit is {MAX_ROWS:,} rows.")
    except csv.Error:
        raise FileProblem(
            f'Row {number + 1} has a quote mark (") in the wrong place, so the rows after it '
            "cannot be read safely. Please correct that row and try again."
        )
    return lines, empty_lines


def check_columns(columns):
    missing = [name for name in COLUMNS if name not in columns]
    if missing:
        label = "This column is missing" if len(missing) == 1 else "These columns are missing"
        raise FileProblem(f"{label}: {', '.join(missing)}.")

    for name in COLUMNS:
        if columns.count(name) > 1:
            # We cannot know which of the two is the right one.
            raise FileProblem(f"The column {name} is in the file more than once.")


def make_row(number, cells, columns):
    row = CsvRow(number=number, cells=cells, values=dict(zip(columns, cells)))
    if len(cells) != len(columns):
        # Now we cannot know which value belongs to which column, so the row must be refused.
        row.problem = f"Wrong number of columns ({len(cells)} instead of {len(columns)})"
    return row
