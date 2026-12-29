"""Turns saved values into text for people: messages, history and CSV downloads."""


def format_money(amount):
    """1250.5 becomes Rs 1,250.50 and -500 becomes -Rs 500.00"""
    sign = "-" if amount < 0 else ""
    return f"{sign}Rs {abs(amount):,.2f}"


def format_date(day):
    """2026-12-31 becomes 31/12/2026"""
    return f"{day.day:02}/{day.month:02}/{day.year:04}"


def format_phone(phone):
    """+923001234567 becomes +92 300 1234567"""
    if not phone:
        return ""
    return f"{phone[:3]} {phone[3:6]} {phone[6:]}"
