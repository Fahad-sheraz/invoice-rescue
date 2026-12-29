"""Decides which customer an invoice belongs to.

The rules:
1. Look for a customer with the same phone.
2. If there is none, look for the same email, but only if the invoice or that customer has no phone.
   Two different phones mean two different customers, even if the email is the same.
3. If there is still none, it is a new customer.

Nothing here touches the database, so the preview can use the same rules without saving.
"""
from dataclasses import dataclass


@dataclass
class KnownCustomer:
    name: str
    phone: str
    email: str
    id: int | None = None  # None means: not saved in the database yet
    has_new_details: bool = False  # True means: a blank phone or email was filled in


class CustomerBook:
    """An address book in memory. We can look up a customer by phone or by email."""

    def __init__(self, customers=()):
        self.by_phone = {}
        self.by_email = {}  # one email can belong to several customers, so each entry is a list
        for customer in customers:
            self.remember(customer)

    def remember(self, customer):
        if customer.phone:
            self.by_phone[customer.phone] = customer
        if customer.email:
            same_email = self.by_email.setdefault(customer.email, [])
            if customer not in same_email:
                same_email.append(customer)

    def find(self, phone, email):
        if phone in self.by_phone:
            return self.by_phone[phone]
        for customer in self.by_email.get(email, []):
            if not phone or not customer.phone:
                return customer
        return None

    def find_or_add(self, name, phone, email):
        """Return the customer for these details. Nothing is overwritten, only blanks are filled."""
        customer = self.find(phone, email)
        if customer is None:
            customer = KnownCustomer(name, phone, email)
        elif (phone and not customer.phone) or (email and not customer.email):
            customer.phone = customer.phone or phone
            customer.email = customer.email or email
            customer.has_new_details = True
        self.remember(customer)
        return customer


def describe_shared_customer(customer, name, phone, email):
    """Warn the admin when two different names turn out to be one customer."""
    if customer is None or customer.name.lower() == name.lower():
        return ""
    same_phone = phone and phone == customer.phone
    same_email = email and email == customer.email
    if same_phone and same_email:
        return f"Same phone and email as {customer.name}"
    if same_phone:
        return f"Same phone as {customer.name}"
    return f"Same email as {customer.name}"
