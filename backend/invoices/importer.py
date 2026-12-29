"""Checks an uploaded file from start to end."""
from collections import Counter
from dataclasses import dataclass

from .classify import CONFLICT, DUPLICATE, REJECTED, VALID, classify_rows
from .csv_file import CsvFile, read_csv_file
from .customers import CustomerBook


@dataclass
class CheckedFile:
    file_name: str
    csv_file: CsvFile
    results: list  # one RowResult for every row

    @property
    def counts(self):
        found = Counter(result.result for result in self.results)
        return {name: found[name] for name in (VALID, DUPLICATE, CONFLICT, REJECTED)}


def check_file(file_name, data):
    """Read, clean and classify a file. This saves nothing."""
    csv_file = read_csv_file(file_name, data)
    results = classify_rows(csv_file.rows, known_invoices={}, customers=CustomerBook())
    return CheckedFile(file_name, csv_file, results)
