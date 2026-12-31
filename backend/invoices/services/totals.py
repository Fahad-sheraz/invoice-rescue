"""All money calculations. No other file adds up money.

The rules:
- Net collected = paid minus refunds.
- Pending money is not here yet, so it is shown alone and is never part of net.
- Cancelled invoices are not counted.
"""
from decimal import Decimal

from django.db.models import Case, Count, F, Min, Sum, When
from django.db.models.functions import ExtractMonth, ExtractYear, Lower

from .cleaning import PAYMENT_METHODS
from .filters import filter_invoices
from .formatting import format_count, format_money, format_month

# Refunds are saved as positive numbers. For adding up they count as minus.
SIGNED_AMOUNT = Case(When(status="refunded", then=-F("amount")), default=F("amount"))

STATUS_LABELS = {
    "": "All invoices",
    "paid": "Paid",
    "pending": "Pending",
    "refunded": "Refunded",
    "cancelled": "Cancelled",
    "net": "Net collected",
}


def signed_amount(invoice):
    """The amount as it counts: a refund is money that went out."""
    return -invoice.amount if invoice.status == "refunded" else invoice.amount


def add_up(invoices):
    """Return the number of invoices and their sum."""
    result = invoices.aggregate(count=Count("id"), amount=Sum(SIGNED_AMOUNT))
    return {"count": result["count"], "amount": result["amount"] or Decimal("0.00")}


def dashboard_totals():
    refunds = add_up(filter_invoices(status="refunded"))
    return {
        "net": add_up(filter_invoices(status="net")),
        "paid": add_up(filter_invoices(status="paid")),
        # The word "Refunds" already says that this money went out, so we show it without a minus.
        "refunded": {"count": refunds["count"], "amount": abs(refunds["amount"])},
        "pending": add_up(filter_invoices(status="pending")),
        "cancelled": add_up(filter_invoices(status="cancelled")),
        "by_method": net_by_method(),
        "by_month": net_by_month(),
    }


def net_by_method():
    # "Cheque" and "cheque" are the same method, so we group by the name in lower case.
    rows = (
        filter_invoices(status="net")
        .order_by()
        .values(key=Lower("payment_method"))
        .annotate(name=Min("payment_method"), count=Count("id"), amount=Sum(SIGNED_AMOUNT))
    )
    standard_order = list(dict.fromkeys(PAYMENT_METHODS.values()))

    def position(row):
        is_new = row["name"] not in standard_order
        return is_new, 0 if is_new else standard_order.index(row["name"]), row["key"]

    return [
        {"method": row["name"], "count": row["count"], "amount": row["amount"]}
        for row in sorted(rows, key=position)
    ]


def net_by_month():
    """The month comes from the invoice date. The newest month is first."""
    rows = (
        filter_invoices(status="net")
        .order_by()
        .values(year=ExtractYear("invoice_date"), number=ExtractMonth("invoice_date"))
        .annotate(count=Count("id"), amount=Sum(SIGNED_AMOUNT))
        .order_by("-year", "-number")
    )
    return [
        {
            "month": f"{row['year']:04}-{row['number']:02}",
            "name": format_month(f"{row['year']:04}-{row['number']:02}"),
            "count": row["count"],
            "amount": row["amount"],
        }
        for row in rows
    ]


def describe_list(status="", method="", month="", search=""):
    """The line above the invoice list, for example "Paid: 9 invoices, Rs 20,650.50"."""
    invoices = filter_invoices(status, method, month, search)
    parts = [STATUS_LABELS[status], method, format_month(month) if month else "", search.strip()]
    title = ", ".join(part for part in parts if part)
    count = format_count(invoices.count(), "invoice")

    if status == "refunded":
        amount = format_money(abs(add_up(invoices)["amount"]))
        return f"{title}: {count}, {amount} paid back (so the rows have a minus)"
    if status:
        return f"{title}: {count}, {format_money(add_up(invoices)['amount'])}"

    # Without a status the list also has pending and cancelled invoices. They are not collected money.
    net = add_up(filter_invoices("net", method, month, search))["amount"]
    return f"{title}: {count}, net collected {format_money(net)} (pending and cancelled are not counted)"
