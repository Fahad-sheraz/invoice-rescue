# Update for the client

Hello,

Your invoice import app is ready to test. I tried it with your file `client-invoices.csv` (20 rows).

**The result**

- 13 invoices are ready to import.
- 1 row was there twice, so the app skipped it.
- 1 invoice is there with two different amounts. You need to choose.
- 5 rows have a mistake. The app did not import them.

After the import, the net amount is **Rs 19,050.50**: Rs 20,650.50 paid, minus Rs 1,600.00 refunds. Pending is
Rs 750.25. The cancelled invoice (Rs 2,600.00) is not counted.

**Please correct these 5 rows** and send them again in a new file:

| Row | Invoice | Customer | What is wrong |
|---|---|---|---|
| 6 | INV-1003 | Bilal Ahmed | The email has two @ signs: `bilal@@example.com` |
| 9 | INV-1006 | Ayesha Khan | The date 31/02/2026 does not exist |
| 13 | INV-1010 | Zainab Tariq | The phone number `0300-123` is too short |
| 14 | INV-1011 | Omar Farooq | The amount `1,00O` has the letter O instead of a zero. Is it 1,000 or 100? |
| 19 | (missing) | No Invoice | There is no invoice number |

**Please answer these questions**

1. INV-1002 (Sara Ahmed): is the right amount Rs 2,000 or Rs 2,500? Until you decide, the app uses Rs 2,000.
2. INV-1005 (Usman Tariq): what is the phone number?
3. INV-1013 (Imran Sheikh): the amount is 0. Is that right?
4. Ali Khan and Ahmed Ali have the same phone and email. The app counts them as one customer. Is that right?
5. The app accepts only Pakistani mobile numbers. Do you also need landlines or numbers from other countries?
6. A minus amount is only allowed for a refund. Is that right for you?
7. If a file has a new payment method, for example "Cheque", the app keeps it as it is written. Is that okay?

You can import the same file again at any time. The app will not save an invoice twice.

Thank you!
