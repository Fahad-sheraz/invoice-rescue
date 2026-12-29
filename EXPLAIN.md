# How Invoice Rescue works

Simple notes, so I can explain this project without help. There is one part for each checkpoint.

---

# Checkpoint 1: preview

## What each file does

**Backend (Django), folder `backend/`**

| File | What it does |
|---|---|
| `config/settings.py` | All settings. Secrets come from `.env`, never from the code. |
| `config/urls.py` | `/api/...` goes to Django. Every other address shows the React app. |
| `invoices/cleaning.py` | One small function for each value: phone, date, amount, email, method, status. No database. |
| `invoices/csv_file.py` | Turns the uploaded file into rows. Stops if the whole file is bad. |
| `invoices/classify.py` | Decides for each row: valid, duplicate, conflict or rejected. |
| `invoices/customers.py` | Decides which invoices belong to one customer. |
| `invoices/importer.py` | Puts the steps together: read, clean, classify. |
| `invoices/formatting.py` | Writes values for people, for example `Rs 1,250.50`. |
| `invoices/serializers.py` | Turns the result into JSON for React. |
| `invoices/views.py` | The API. No business rules here. |
| `invoices/login.py`, `session_login.py` | Login, logout, and how the API knows who is logged in. |
| `invoices/request_data.py` | Reads text that the browser sends, safely. |
| `conftest.py`, `invoices/tests/` | The tests. `tests/browser/` opens the real pages in a real browser. |

**Frontend (React), folder `frontend/src/`**

| File | What it does |
|---|---|
| `App.jsx` | Asks Django who is logged in. Shows the login page or the app. |
| `api.js` | Every request to Django goes through this file. It also sends the CSRF token. |
| `format.js` | Shows dates and money in our style. |
| `index.css` | Colours, sizes and fonts from the design. |
| `components/` | Shared parts: Sidebar, Button, Alert, DataTable, CountCard, StatusBadge ... |
| `pages/` | One file for each page. |

## How the data moves

1. I choose a CSV file. React sends it to `/api/imports/preview/`.
2. `csv_file.py` reads it. If it is not a CSV, is empty, or a column is missing, we stop with a clear message.
3. `classify.py` goes through the rows from top to bottom. `cleaning.py` cleans every value.
4. Every row gets one result, and a reason or a warning.
5. Django sends the result as JSON. React shows it. **Nothing is saved.**

## My 2-minute talk

> The client has messy invoice files. If we import them directly, the money totals are wrong. So the app
> first shows a preview, and saves nothing.
>
> Each value has its own cleaning function. For example, `0300-1234567` and `+92 300 1234567` become the
> same phone number. If a value is not clear, we do not guess. `1,00O` has the letter O, so the row is
> rejected, and the admin sees the reason.
>
> Then every row gets one of four results. Valid means it is new. Duplicate means the same invoice with the
> same details. Conflict means the same invoice number, but something is different. Rejected means a rule failed.
>
> In the client's file there are 20 rows: 13 valid, 1 duplicate, 1 conflict and 5 rejected. That is 20,
> so no row is lost.
>
> All rules are in Django. React only shows the result. So there is one place to look for a rule, and I can
> test each rule without a browser.

## 5 questions the reviewer may ask

**1. Why do you use `Decimal` and not `float`?**
A float cannot hold values like 0.10 exactly. After many additions the total would be a little wrong.

**2. Why is `1,50` rejected?**
It could mean 1.50 or 150. We never guess with money, so the client must correct it.

**3. How do you compare two versions of an invoice?**
I clean all details, put them in one text, and make a hash of it, called a fingerprint. The same details
always give the same fingerprint, even if they were written in another way.

**4. Why are Ali Khan and Ahmed Ali one customer?**
They have the same phone number. The phone is the best way to recognise a person. Each invoice still keeps
its own name, and the admin sees a warning.

**5. Why does one wrong quote mark stop the whole file?**
A quote that is never closed makes the CSV reader put all the next rows into one cell. Those invoices would
disappear without a message. It is safer to stop and say which row to correct.
