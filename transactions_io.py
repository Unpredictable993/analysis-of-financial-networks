"""Reading transactions from csv and working with timestamps"""
import csv
from datetime import datetime


def parse_timestamp(value):
    """
    Converts a timestamp string to datetime.
    Accepts a date ('2025-01-01') or a date with time
    ('2025-01-01 10:30', '2025-01-01T10:30:00').
    """
    return datetime.fromisoformat(value.strip())


def days_between(earlier, later):
    """Number of days between two datetimes, fractional part included"""
    return (later - earlier).total_seconds() / 86400


def read_transactions(path):
    """
    Reads a csv file with columns source, target, amount, timestamp.
    The header row is optional. Empty rows and self-transfers are skipped.
    Raises ValueError with the line number if a row is malformed.
    Returns a list of (source, target, amount, timestamp).
    """
    transactions = []
    with open(path, "r", encoding="utf-8", newline="") as file:
        for line_no, row in enumerate(csv.reader(file), 1):
            if not any(cell.strip() for cell in row):
                continue
            if len(row) != 4:
                raise ValueError(
                    f"{path}, рядок {line_no}: очікується 4 колонки, отримано {len(row)}")

            sender, recipient, amount, timestamp = (cell.strip() for cell in row)

            # header row
            if line_no == 1 and sender.lower() == "source":
                continue

            try:
                amount = float(amount)
                parse_timestamp(timestamp)
            except ValueError:
                raise ValueError(
                    f"{path}, рядок {line_no}: некоректна сума або дата: {row}") from None

            if sender == recipient:
                continue

            transactions.append((sender, recipient, amount, timestamp))
    return transactions
