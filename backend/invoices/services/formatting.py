"""Turns saved values into text for people: messages, history and CSV downloads."""
from django.utils import timezone

MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]  # fmt: skip


def format_money(amount):
    """1250.5 becomes Rs 1,250.50 and -500 becomes -Rs 500.00"""
    sign = "-" if amount < 0 else ""
    return f"{sign}Rs {abs(amount):,.2f}"


def format_date(day):
    """2026-12-31 becomes 31/12/2026"""
    return f"{day.day:02}/{day.month:02}/{day.year:04}"


def format_month(month):
    """2026-12 becomes December 2026"""
    year, number = month.split("-")
    return f"{MONTHS[int(number) - 1]} {year}"


def format_time(moment):
    """A moment in Pakistan time (see TIME_ZONE in settings.py): 25/12/2026 3:45 PM"""
    local = timezone.localtime(moment)
    hour = local.hour % 12 or 12  # 0 o'clock is 12 AM
    half = "AM" if local.hour < 12 else "PM"
    return f"{format_date(local)} {hour}:{local.minute:02} {half}"


def format_phone(phone):
    """+923001234567 becomes +92 300 1234567"""
    if not phone:
        return ""
    return f"{phone[:3]} {phone[3:6]} {phone[6:]}"


def format_count(count, word):
    """1 invoice, 2 invoices"""
    return f"{count:,} {word}{'' if count == 1 else 's'}"
