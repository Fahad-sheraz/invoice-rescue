# Build "Invoice Rescue"

Build a complete web app that lets a small business admin safely import messy invoice CSV files. Follow this whole document and build **everything in one run**. If something is unclear, choose the option that is safest for the client's data, write it in the README under "Assumptions", and carry on.

I am a student. I must explain this code to my reviewer without any AI help. So:

- Write simple, readable code: small functions, clear names, short comments that say **why**.
- No clever tricks. Add a library that is not listed here only if it is really needed, and explain why in `EXPLAIN.md`.
- Never silently drop or overwrite client data. Every CSV row must end as imported, duplicate, conflict or rejected.

## 0. How you must work

**Do not stop between checkpoints. Build the whole app, from setup to the final check, in one run.** Do not ask "should I continue?". Do not leave TODOs, fake data, empty pages or buttons that do nothing.

**Before you start, do one check** and ask me for everything you need in one message:

- my operating system, and that Python, Node.js, Git and PostgreSQL are installed
- that the 3 files in section 1 are here
- that the database works. Create `.env` from `.env.example` and tell me which line to fill in. I type the database password into `.env` myself, never into this chat.

If everything is fine, do not ask anything. Start.

**While you build:**

- Work in the order of section 10. My reviewer wants to see this order in Git.
- Commit after each finished part with a clear message, and add a Git tag at each checkpoint: `checkpoint-1`, `checkpoint-2`, `checkpoint-3`. Never make one big commit at the end. Do not change commit dates. Do not push; I will push.
- At each checkpoint run all tests. If a test fails, fix the code before you go on. Never delete or weaken a test to make it pass.
- At each checkpoint add a section to `EXPLAIN.md` in very simple English: what each new file does, how the data moves, a 2-minute talk I can practise, and 5 questions the reviewer may ask with short answers.
- If one problem does not get solved after 3 different tries, write it in `PROBLEMS.md` (what is done, what fails, what you tried), finish everything else, and tell me at the end.

**Stop early only if** you need something only I can do (install a program, type a password, make an account), or if continuing could delete my files or data.

## 1. Files I have put in this folder

- `PROMPT.md`: this file
- `client-invoices.csv`: the sample file. Move it to `sample/client-invoices.csv`. Do not change its contents.
- `stitch_invoice.zip`: the design of 9 screens. Unzip it into `design/`. The screens are inside one parent folder, and each screen folder has `code.html` and `screen.png`. `invoice_rescue_design_system.md` has the colours, fonts and spacing.

If a file is missing, tell me in the first check.

## 2. Technology

| Part | Use |
|---|---|
| Frontend | React with Vite, JavaScript (not TypeScript), React Router, Tailwind CSS |
| Backend | Python, Django, Django REST Framework |
| Database | PostgreSQL on my computer, Supabase (PostgreSQL) for the live app |
| Tests | pytest with pytest-django, and Playwright to test the real pages in a browser and take screenshots |
| Hosting | Render, as one service: Django serves the API and the built React files (WhiteNoise) |

Use current stable versions that work together, and pin them in `requirements.txt` and `package-lock.json`.

```
invoice-rescue/
  backend/    Django project, app "invoices"
  frontend/   React app
  design/     Stitch files, only for reference
  sample/     client-invoices.csv
  README.md  EXPLAIN.md  DEMO_SCRIPT.md  CLIENT_UPDATE.md
  .env.example  .gitignore
```

In the backend keep these apart, so each is easy to explain:

- `cleaning.py`: functions that clean one value (phone, date, amount, email, method, status). No database here.
- `classify.py`: decides if a row is valid, duplicate, conflict or rejected
- `importer.py`: saves an import
- `totals.py`: all money calculations
- `views.py`: API only, no business rules

All rules live in Django. React only shows data and sends actions.

## 3. Cleaning rules

**All fields:** trim spaces at both ends and collapse repeated spaces.

**Invoice number:** required. Compare in upper case.

**Customer name:** required. Keep the name exactly as written on each invoice (after trimming).

**Email:** lower case. Present but invalid → reject. Blank → allowed, with a preview warning.

**Phone (Pakistani mobile):**
- Remove spaces, dashes, dots and brackets.
- Accept `03XXXXXXXXX`, `+923XXXXXXXXX`, `923XXXXXXXXX`, `00923XXXXXXXXX`, `3XXXXXXXXX`.
- Save as `+923XXXXXXXXX`. Show as `+92 300 1234567`.
- Present but wrong → reject. Blank → save with a warning and put it in Needs Review.

**Date:** accept `DD/MM/YYYY`, `YYYY-MM-DD` and `12 Dec 2026`. Slash dates are always day first. A date that does not exist (31/02/2026) → reject.

**Amount:**
- Accept `2000`, `Rs 1,250.50`, `Rs. 900`, `PKR 900`, `(500)`, `-500`, and Pakistani commas like `1,25,000`.
- Use `Decimal`, never `float`. More than 2 decimals → reject.
- `1,00O` has the letter O → reject. Never guess the value.
- `1,50` → reject, because the comma is unclear.
- Always store a **positive** number. The status says if it is a refund.
- Brackets or minus are only allowed with status "refunded". With any other status → reject.
- 0 → save with a warning and put it in Needs Review.

**Payment method:** ignore capital letters. "Bank" and "Bank Transfer" both become `Bank Transfer`. Standard names: Cash, Card, Bank Transfer, JazzCash, EasyPaisa. Any other text is kept as written. Blank → reject.

**Status:** paid, pending, refunded, cancelled (also accept "canceled"). Ignore capital letters. Anything else → reject.

**The file:**
- Read UTF-8 with or without BOM, and Windows-1252 if UTF-8 fails. Use Python's `csv` module.
- Not a CSV, empty, or a column missing → do not show a preview. Show a clear message that names the missing columns.
- A row with the wrong number of columns → reject that row.
- Fully empty lines are not invoices. Ignore them, but show the count if there are any.
- Row numbers match the spreadsheet: the header is row 1, the first invoice is row 2.
- Limits: 5 MB and 10,000 rows.
- One row can have several problems. Show all of them together.

## 4. Valid, duplicate, conflict or rejected

Check rows from top to bottom. A valid row earlier in the file counts as "already there" for the rows below it.

1. Any cleaning rule fails → **rejected**, with the reasons
2. Invoice number is new → **valid**, with warnings if needed
3. Invoice number exists and all cleaned details match a **known version** → **duplicate**, skip it
4. Invoice number exists and any detail is different → **conflict**. Do not overwrite.

"Details" means: customer name (ignore capital letters), phone, email, date, amount, payment method and status.

**Known versions, very important.** For each invoice, store a fingerprint (hash) of every version we have already dealt with:

- the version first imported
- the version after an admin fix
- both versions of a conflict after the admin has decided

Without this, fixing a phone in Needs Review and importing the old file again would create a false conflict. When a row matches a conflict that is still open, count it as a conflict but do **not** create a second one.

**One customer:**
- Match by phone first.
- If there is no phone match, match by email, but only if the row or the saved customer has no phone.
- Otherwise create a new customer.
- Ali Khan and Ahmed Ali have the same phone and email, so they are **one customer**. Each invoice still keeps its own written name. Show the warning "Same phone and email as Ali Khan".

## 5. Preview and import

- **Preview saves nothing** in the database: not the file, not the rows.
- When the admin clicks Import, React sends the same file again with the counts the admin saw. Django checks it again. If the counts are now different, save nothing and show the new preview with a message.
- Save the whole import in one database transaction. If it fails, nothing is saved.
- `invoice_no` is unique in the database as a last safety net.
- For every row in every import, store: row number, original data, result, reason or warning.
- The counts must always add up: imported + skipped + conflicts + rejected = total rows.
- If the preview has 0 new rows, the button says "Finish import (0 new records)", so the re-import is still recorded in History.
- **Error report CSV:** row number, the original columns exactly as they were, and the reason. It can be downloaded from the result page and from History.

## 6. Conflicts, Needs Review and History

**Conflicts**
- Show the saved version and the new version side by side. Highlight only the fields that are different.
- The saved version stays active until the admin chooses.
- "Keep old" and "Use new" must have the **same button style**, so we do not push the admin to one answer.
- The Resolved tab shows the decision, who made it and when.

**Needs Review**
- Lists saved invoices with a missing phone or a zero amount.
- Fixing uses the same cleaning rules. A wrong phone or amount shows an error and is not saved.
- If a new phone belongs to an existing customer, link the invoice to that customer.
- For a zero amount, the admin can type the right amount or choose "Amount is really 0". Both need a click on Save and an optional note.
- A fixed invoice leaves the list, and the totals update.

**History**
- Imports tab: file name, date and time, imported, skipped, conflicts, rejected, error report link.
- Changes tab: date and time, invoice, field, old value, new value, changed by, note.
- Every fix and every conflict decision is written to Changes. The app has no way to edit or delete history.
- Show times in Asia/Karachi.

## 7. Dashboard, invoices and export

**Money rules, only in `totals.py`:**
- Paid = sum of paid invoices
- Refunds = sum of refunded invoices
- Net collected = Paid − Refunds. Do not create a fake original invoice for a refund.
- Pending is shown alone, never inside net.
- Cancelled is stored and shown as "not counted".
- By payment method and by month show **net**. Month comes from the invoice date.

**Clickable totals:** every total, method, month and the cancelled note opens the Invoices page with the right filter in the URL. The dashboard and the invoice list must use the **same filter function**, so they always match. The list shows the number of invoices and the total, for example "Net collected: 11 invoices, Rs 19,050.50". Show refunded amounts with a minus sign in the list, so the rows visibly add up.

**Invoices page:** search by invoice number, customer or phone (any phone format), and filter by status, payment method and month. Filters work together. Add page numbers when there are more than 50 rows.

**Clean CSV export:** same 8 column names as the sample file. Exports exactly what is filtered on screen, on all pages. Dates as `YYYY-MM-DD`, amounts like `1250.50`, phones like `+92 300 1234567`. Importing this export again must create 0 new records and 0 conflicts.

**Safe CSV files:** in both CSV downloads, if a text value starts with `=`, `+`, `-` or `@`, put `'` in front so Excel does not run it as a formula. Leave normal phone numbers and amounts unchanged.

## 8. Login and security

- Django session login with CSRF protection. There is one kind of user: admin. No sign-up page.
- Every API needs login, except the login API itself.
- I create the admin with `createsuperuser`. Never write a password in the code, README or tests for the live app.
- During development use the Vite proxy, so we do not need open CORS rules.
- Secrets come only from environment variables: `SECRET_KEY`, `DATABASE_URL`, `DEBUG`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`. Commit `.env.example` with fake values. `.env` is in `.gitignore`.
- `DEBUG` is off and secure cookies are on in the live app.

## 9. Turn the design into React

- Convert all 9 `code.html` files to React. The app must **look the same as the zip**: same layout, colours, fonts, spacing, icons, table style and text. Do not redesign it or use another UI style.
- For each screen, open `screen.png` first, then build the page. Take a screenshot of your page at 1280 px wide and compare the two pictures. Fix the differences and compare again, until only the changes listed below are different.
- Read the Tailwind colours, fonts and sizes from the `tailwind.config` inside the HTML and from the design system file. Install Tailwind in Vite. Do not use the Tailwind CDN link.
- Do not copy the same HTML 9 times. Make shared components: Sidebar, PageHeader, StatusBadge, CountCard, DataTable, Button, Alert, Tabs, SidePanel.
- **All names, numbers and rows in the HTML are examples. Never hardcode them.** Everything comes from the API.
- Dates on screen: `DD/MM/YYYY`. Amounts: `Rs 1,250.50`, right-aligned, always 2 decimals.

Fix these design mistakes:

1. Import Preview: "Show 13 rows" lists only 9 rows in the design. Show all valid rows.
2. The Conflicts and Needs Review numbers in the sidebar must come from saved data. Hide them when they are 0.
3. Invoices: the arrows cover the text in the filter boxes. Add space.
4. Conflicts: make both buttons the same style.
5. Login: leave the username empty, and show the error only after a wrong login.
6. Import: show the "This file is not a CSV" error only when it happens.

Build these missing parts in the same style: the zero-amount form, the Resolved tab, the Changes tab, badges for Pending, Refunded and Cancelled, and loading, empty and error messages for every page. Buttons must be disabled while saving, so a double click does nothing twice. Forms need labels and must work with the keyboard.

## 10. Order of work (no stops)

### Checkpoint 1: preview

- Project setup, Git, login, `cleaning.py`, `classify.py`, preview API, Import page and Import Preview page
- Tests for cleaning, duplicates and conflicts
- At this point the later pages are disabled in the sidebar, and the "Import 13 valid rows" button is visible but disabled.
- Upload the real `sample/client-invoices.csv` in the browser. Save a full-page screenshot as `screenshots/checkpoint-1-preview.png`. It must show 13 / 1 / 1 / 5, the reasons and the warnings.
- Commit, tag `checkpoint-1`, tell me in one line that the screenshot is ready, and **continue**.

### Checkpoint 2: the full app

- Database models, real import, result page, Conflicts, Needs Review, Dashboard, Invoices, History, both CSV downloads
- All pages and buttons now work. Nothing is disabled any more.
- Tests for all of it. Save a screenshot of every page in `screenshots/`.
- Commit, tag `checkpoint-2`, and **continue**.

### Checkpoint 3: proof and ready to go live

- Prove the re-import and save a screenshot of the second result with 0 imported
- Finish all tests, README, `DEMO_SCRIPT.md`, `CLIENT_UPDATE.md`, and all files needed for Render and Supabase
- Do the final check in section 13. Commit and tag `checkpoint-3`.
- Only now stop, because the live accounts need me.

## 11. Exact results the tests must check

Use `sample/client-invoices.csv` (20 data rows).

**First import: 13 imported, 1 skipped, 1 conflict, 5 rejected**

- Rejected: row 6 (invalid email), row 9 (date does not exist), row 13 (phone too short), row 14 (letter O in amount), row 19 (missing invoice number)
- Duplicate: row 4, same as row 2
- Conflict: row 5, INV-1002, Rs 2,500.00 but row 3 says Rs 2,000.00
- Warnings: row 8 (phone missing), row 12 (same phone and email as Ali Khan), row 16 (amount is 0)
- Needs Review has 2 invoices: INV-1005 and INV-1013
- 12 customers

**Dashboard after the first import**

| Total | Amount (Rs) | Invoices |
|---|---|---|
| Paid | 20,650.50 | 9 |
| Refunds | 1,600.00 | 2 |
| Net collected | 19,050.50 | 11 |
| Pending | 750.25 | 1 |
| Cancelled, not counted | 2,600.00 | 1 |

Net by method: Cash 5,750.50, Card 5,300.00, Bank Transfer 8,200.00, JazzCash 900.00, EasyPaisa -1,100.00. Net for December 2026: 19,050.50.

**Import the same file again**

| Situation | Imported | Skipped | Conflicts | Rejected |
|---|---|---|---|---|
| Conflict still open | 0 | 14 | 1 (same one, no new conflict) | 5 |
| After "Keep old" or "Use new" | 0 | 15 | 0 | 5 |
| After fixing the phone and the zero amount, conflict still open | 0 | 14 | 1 | 5 |

**After "Use new" for INV-1002:** paid 21,150.50, net 19,550.50, Card 5,800.00.

**Import the app's own clean export:** 0 imported, 13 skipped, 0 conflicts, 0 rejected.

**Also test:**

- every date, amount and phone format in section 3, good and bad
- `0300-1234567` and `+92 300 1234567` become one customer
- `(500)` refunded and `500` refunded give the same result
- same number and amount but a different date or method → conflict
- preview leaves the database unchanged
- if saving fails in the middle, nothing is saved
- totals across at least 3 different months and 2 years (make a small extra test file, because the sample has only December 2026)
- every dashboard total equals the sum of the invoices behind its link
- every API refuses a user who is not logged in

If your result is different from these numbers, the code is wrong. Do not change the numbers. Tell me.

## 12. Going live (after everything is built)

First read the current Render and Supabase docs, because these services change. Then guide me one step at a time. I will make the accounts and type every password myself. Never ask me to paste a password or key into this chat.

- One Render web service builds React and runs Django with Gunicorn. If building Node and Python together is hard there, use a simple Dockerfile and explain it.
- Use Supabase's **Session pooler** connection string, because Render cannot reach the direct one without a paid add-on.
- Supabase can expose tables through its own Data API. Make sure our tables **cannot** be read that way. Show me the setting and how to test it.
- Run migrations on the live database. I create the live admin with `createsuperuser` from my computer.
- Never run tests against the live database.
- Free plans can sleep. Remind me in `DEMO_SCRIPT.md` to open the site before the demo.

**README.md:** what the app does, setup steps from zero, environment variables, how to run the tests, how to deploy, and all assumptions. List these as my own assumptions that the client can change: only Pakistani mobile numbers, negative amounts only for refunds, a new payment method is kept as written.

**DEMO_SCRIPT.md:** a 5-minute script: login, preview, import, conflict, Needs Review, click a total, import the same file again with 0 new records, History, tests passing. It must start from an empty database, so the numbers match section 11. Explain how to empty the demo database safely.

**CLIENT_UPDATE.md:** a short message to the client in simple English: what is done, what they must correct in the 5 rejected rows, and which decisions they still need to make.

## 13. Final check before you say "done"

Do this yourself, in a real browser with an empty database. Do not trust the code only because it looks right.

1. Run every test. Show me the real output.
2. Log in, upload the sample file, and check the preview: 13 / 1 / 1 / 5.
3. Import it, and check every number in section 11 on the screen.
4. Click **every** total, method and month on the dashboard. The list must add up to the same number.
5. Import the same file again: 0 imported, 14 skipped, 1 conflict, 5 rejected.
6. Fix the missing phone and the zero amount. Try a wrong phone too; it must be refused. Check the Changes tab.
7. Try "Keep old" and "Use new", each from a fresh database.
8. Download both CSV files, open them and check their contents. Import the clean export again: 0 new records.
9. Try bad files: a PNG, an empty file, a CSV with a missing column.
10. Compare all 9 pages with `screen.png` from the zip one last time. Check the browser console for errors.
11. Search the whole Git history for passwords and keys. There must be none.
12. Read this document again from the top. Make a table with every requirement, "done" or "not done", and where the proof is (test name or screenshot).

Fix everything that is wrong, then repeat the steps it touches. Be honest: if something is not done or not tested, say so.

At the end give me, in simple English:

- the table from step 12
- the exact commands to start the app
- what I must do myself (GitHub, Supabase, Render), one step at a time

Now do the first check, then build everything without stopping.
