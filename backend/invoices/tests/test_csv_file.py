"""The uploaded file: encodings, bad files, limits and row numbers."""
import pytest

from invoices.services import csv_file
from invoices.services.csv_file import FileProblem, read_csv_file

from .helpers import COLUMNS, make_csv

HEADER = ",".join(COLUMNS)


def read(data, name="invoices.csv"):
    return read_csv_file(name, data)


def problem(data, name="invoices.csv"):
    with pytest.raises(FileProblem) as error:
        read(data, name)
    return str(error.value)


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "cp1252"])
def test_these_encodings_are_read(encoding):
    data = make_csv({"customer_name": "José Café"}).decode().encode(encoding)
    assert read(data).rows[0].values["customer_name"] == "José Café"


def test_a_picture_is_not_a_csv_even_if_it_is_renamed():
    picture = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
    assert problem(picture, "photo.png") == "This file is not a CSV."
    assert problem(picture, "photo.csv") == "This file is not a CSV."


@pytest.mark.parametrize("data", [b"", b"\n\n", b"  \n,,,\n"])
def test_empty_file(data):
    assert problem(data) == "This file is empty."


def test_file_with_only_column_names():
    assert problem(HEADER.encode()) == "This file has column names but no invoices."


def test_missing_columns_are_named():
    one = make_csv({}, columns=[name for name in COLUMNS if name != "phone"])
    two = make_csv({}, columns=[name for name in COLUMNS if name not in ("phone", "status")])
    assert problem(one) == "This column is missing: phone."
    assert problem(two) == "These columns are missing: phone, status."


def test_a_column_that_is_there_twice_is_refused():
    assert "more than once" in problem(make_csv({}, columns=COLUMNS + ["amount"]))


def test_column_names_may_have_capitals_spaces_and_another_order():
    data = make_csv({}).replace(b"invoice_no", b" Invoice_No ")
    assert read(data).rows[0].values["invoice_no"] == "INV-1"
    assert read(make_csv({}, columns=COLUMNS[::-1])).rows[0].values["invoice_no"] == "INV-1"


def test_a_row_with_the_wrong_number_of_columns_gets_a_problem():
    rows = read(f"{HEADER}\nINV-1,Ali\nINV-2,A,,,,,,,,extra\n".encode()).rows
    assert rows[0].problem == "Wrong number of columns (2 instead of 8)"
    assert rows[1].problem == "Wrong number of columns (10 instead of 8)"


def test_empty_lines_are_counted_and_row_numbers_match_the_spreadsheet():
    lines = make_csv({"invoice_no": "INV-1"}, {"invoice_no": "INV-2"}).split(b"\r\n")
    checked = read(b"\r\n".join([lines[0], lines[1], b"", b",,,,,,,", lines[2], b""]))
    assert checked.empty_lines == 2
    assert [row.number for row in checked.rows] == [2, 5]


def test_a_quote_mark_in_the_wrong_place_stops_the_whole_file():
    # Without this, the rows after the quote would silently disappear into one cell.
    data = f'{HEADER}\nINV-1,"Ali,,,01/12/2026,5,Cash,paid\nINV-2,Sara,,,01/12/2026,5,Cash,paid\n'
    assert "quote mark" in problem(data.encode())


def test_limits():
    assert "too big" in problem(b"x" * (csv_file.MAX_FILE_SIZE + 1))
    row = b"INV-1,,,,,,,\n"
    exactly = HEADER.encode() + b"\n" + row * csv_file.MAX_ROWS
    assert len(read(exactly).rows) == 10_000
    assert "too many rows" in problem(exactly + row)
