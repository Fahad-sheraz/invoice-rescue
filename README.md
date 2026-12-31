# Invoice Rescue

A small business has messy invoice files (CSV). This app checks a file, shows the admin what is wrong, and imports
only the good rows. It never overwrites or loses data without telling the admin.

- **Preview first.** Nothing is saved until the admin confirms.
- **Every row gets a result:** imported, duplicate, conflict or rejected, with the reason.
- **The same file can be imported again.** Nothing is imported twice.
- **Conflicts:** the same invoice number with other details. The admin sees both versions and chooses.
- **Needs Review:** invoices with a missing phone or a zero amount can be fixed.
- **Dashboard:** every total is a link to the invoices behind it.
- **History:** every import, every fix and every decision, with name and time.
- **Downloads:** a clean CSV export and an error report.

![Import preview](docs/screenshots/import-preview.png)

Made with React (Vite, Tailwind CSS), Django with Django REST Framework, and PostgreSQL.

| Read this | For |
|---|---|
| [EXPLAIN.md](docs/EXPLAIN.md) | how the code works |
| [DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md) | a 5-minute demo |
| [CLIENT_UPDATE.md](docs/CLIENT_UPDATE.md) | a message for the client |
| [FINAL_CHECK.md](docs/FINAL_CHECK.md) | every requirement and its proof |

## Project structure

| Folder or file | What is inside |
|---|---|
| `backend/` | the Django project |
| `backend/config/` | settings and the main web addresses |
| `backend/conftest.py` | things that every test can use |
| `backend/invoices/` | our Django app |
| `backend/invoices/models.py` | the database tables |
| `backend/invoices/api/` | what the browser talks to: addresses, views, login, JSON. No business rules. |
| `backend/invoices/services/` | all business rules: cleaning, classifying, importing, conflicts, reviews, totals, exports |
| `backend/invoices/management/` | our own command `protect_tables` |
| `backend/invoices/migrations/` | the steps that create the tables, made by Django |
| `backend/invoices/tests/` | all tests. `browser/` tests the real pages in a real browser. |
| `frontend/` | the React project |
| `frontend/src/main.jsx` | starts React |
| `frontend/src/App.jsx` | all page addresses and the login check |
| `frontend/src/index.css` | colours, sizes and fonts |
| `frontend/src/pages/` | one file for each page |
| `frontend/src/components/` | shared parts, for example the sidebar, buttons and tables |
| `frontend/src/hooks/` | shared React logic: loading data, page numbers |
| `frontend/src/utils/` | small helpers: requests to Django, dates and money, the login address |
| `frontend/src/assets/fonts/` | the fonts |
| `docs/` | explanations, the demo script, the final check and the original task (`PROMPT.md`) |
| `docs/design/` | the original design, only for reference |
| `docs/screenshots/` | a picture of every page |
| `sample/` | the client's CSV file |
| `build.sh`, `render.yaml` | tell Render how to build and start the app |
| `.env.example` | an example of the settings. Your own `.env` is never in Git. |

## Business rules

Every row is checked from top to bottom. A valid row higher up in the file counts as "already there". The rules are in
`backend/invoices/services/classify.py`.

| Result | When | What happens |
|---|---|---|
| **Rejected** | A value is missing or wrong: no invoice number, a date that does not exist, a wrong email, a wrong phone, an unclear amount | It is not imported. The other rows continue. The error report has the row number, the original data and the reason. |
| **Valid** | The row is correct and the invoice number is new | It is imported, with a warning if needed. |
| **Duplicate** | The invoice number exists and all details are the same as a version we already know | It is skipped. |
| **Conflict** | The invoice number exists, but any detail is different (not only the amount) | Nothing is overwritten. The old version stays until the admin chooses "Keep old" or "Use new". |

**Needs Review:** an invoice with a missing phone or an amount of 0 is imported, and also listed in Needs Review. The admin
fixes it there. Every fix and every conflict decision is written to the History.

**Known versions:** the app remembers the imported version, the version after a fix, and both versions of a decided
conflict. So an old file never creates the same conflict twice.

**Money:** net collected = paid minus refunds. Pending is shown alone. Cancelled is saved but not counted.

### Where duplicates are stopped

1. `classify.py` finds them before saving.
2. `saved_data.py` takes a PostgreSQL lock, so two imports at the same moment cannot mix.
3. **The database is the last safety net** (`models.py`): `invoice_no` is `UNIQUE`, so PostgreSQL refuses a second invoice
   with the same number, even if our Python code has a mistake. A known version (`each_version_only_once`), an open
   conflict (`each_open_conflict_only_once`) and a customer's phone are also unique.

## Start the app on your computer

You need Python 3.12, Node.js 22, Git and PostgreSQL. The commands are for Windows PowerShell, in the project folder.

**1. Install the packages** (only the first time)

```powershell
python -m venv .venv
.venv\Scripts\pip install -r backend\requirements-dev.txt
npm ci --prefix frontend
```

**2. Make the database** (only the first time). It asks for your PostgreSQL password.

```powershell
& "C:\Program Files\PostgreSQL\17\bin\createdb.exe" -U postgres invoice_rescue
```

**3. Make the settings file** (only the first time)

```powershell
Copy-Item .env.example .env
```

Open `.env` and fill in `SECRET_KEY` and the password in `DATABASE_URL`. The file explains how. Git ignores `.env`.

**4. Make the tables and the admin** (only the first time)

```powershell
.venv\Scripts\python backend\manage.py migrate
.venv\Scripts\python backend\manage.py createsuperuser
```

**5. Start** (every time)

```powershell
npm run build --prefix frontend
.venv\Scripts\python backend\manage.py runserver
```

Open <http://localhost:8000> and log in. This is the same way as on the live server: Django shows the built React pages.

**Only if you want to change the React code:** keep `runserver` running, open a second PowerShell window, and run
`npm run dev --prefix frontend`. Then open <http://localhost:5173>. Your changes show up at once.

## Settings

They come from environment variables: the `.env` file on your computer, the Render dashboard on the live server.

| Name | What it is |
|---|---|
| `SECRET_KEY` | a long random text that protects the login |
| `DATABASE_URL` | the address of the database, with the password |
| `DEBUG` | `True` only on your own computer. Without it, it is off. |
| `ALLOWED_HOSTS` | web addresses that may open the app, separated by commas |
| `CSRF_TRUSTED_ORIGINS` | full addresses that may send data, separated by commas |

On Render the last two are only needed for your own domain. The `onrender.com` address is added automatically.

## Run the tests

The browser tests use the built pages, so build them first. The first time, also install the test browser.

```powershell
.venv\Scripts\playwright install chromium
npm run build --prefix frontend
cd backend
..\.venv\Scripts\python -m pytest
```

- Only the delivery proof, one test for each point: `pytest invoices/tests/test_delivery_proof.py -v`
- Only the fast tests: `pytest --ignore=invoices/tests/browser`
- New screenshots: `pytest --save-screenshots`

The tests make their own database and delete it afterwards. They refuse to run on a database that is not on this
computer, so they can never touch the live data.

## Put the app online

One Render web service builds React and runs Django. The database is Supabase (PostgreSQL). I checked their
documentation in December 2026. If a name on the website is different, look for a similar one.

**1. GitHub.** Make an empty **private** repository. Then push the code and the tags:

```powershell
git remote add origin https://github.com/YOUR_NAME/invoice-rescue.git
git push -u origin main --tags
```

**2. Supabase: the database.**

1. Make a project. Choose the region **Singapore**, the same as in `render.yaml`. Save the database password in a safe place.
2. **Switch the Data API off:** Integrations → Data API → **Enable Data API** → off. Our app does not need it.
3. Click **Connect** at the top, choose **Session pooler**, and copy the address. It looks like
   `postgresql://postgres.abc:[YOUR-PASSWORD]@aws-0-ap-southeast-1.pooler.supabase.com:5432/postgres`.
   The direct address does not work, because Render cannot reach it without a paid add-on.
4. Put your password in the address. Special characters must be written in another way, see `.env.example`.

**3. Render: the website.**

1. New → **Blueprint** → choose the GitHub repository. Render reads `render.yaml`.
2. Render asks for `DATABASE_URL`. Paste the address from Supabase there, and nowhere else.
3. Wait until the first deploy is finished. It also makes the tables in the database.

**4. The live admin.** The free plan of Render has no command line, so do this on your computer. In a **new**
PowerShell window, in the project folder:

```powershell
$env:DATABASE_URL = Read-Host "Paste the Supabase address"
.venv\Scripts\python backend\manage.py createsuperuser
```

**Close this window afterwards**, so you do not use the live database by mistake.

**5. Check that nobody can read the tables from outside.** In Supabase, copy the project URL and the *publishable* key
(this key is not secret). Then:

```powershell
curl.exe -i "https://YOUR_PROJECT.supabase.co/rest/v1/invoices_invoice?select=*" -H "apikey: YOUR_PUBLISHABLE_KEY"
```

The answer must be an error, or an empty list `[]`. If you see invoices, stop and check step 2.2.
There is also a second lock: every deploy runs `protect_tables`, which closes all tables for other database users.

**Good to know about the free plans** (December 2026): Render sleeps after 15 minutes without visitors, and needs about
one minute to wake up. Supabase pauses a project after about 7 quiet days. You can resume it in the dashboard.

## Assumptions

**The client can change these:**

- Only Pakistani mobile numbers are accepted.
- Negative amounts are only allowed for refunds.
- A new payment method (for example "Cheque") is kept as written.

**About the file:**

- A quote mark (`"`) in the wrong place stops the whole file. The rows after it cannot be read safely, and we would lose
  invoices without a message. The admin sees which row to correct.
- A line with only commas counts as an empty line. The preview shows how many there are.
- Columns we do not know are not imported. The preview names them. The original text of every cell is still saved.
- A column that is there twice stops the file, because we cannot know which one is right.
- A file with column names but no invoices is refused.
- A blank date, amount, payment method or status is rejected. A blank amount is not the same as 0.
- `10.500` is rejected, because it has more than 2 decimals.
- Text that is too long for the database is rejected (for example a name with more than 200 letters).

**About customers:**

- One phone number is one customer, also if the names are different. The preview shows a warning.
- Without a phone and without an email we never guess. Each invoice then gets its own customer.
- If a customer has no invoices left after a change, the empty customer is removed. The invoices keep all data.

**About conflicts and fixes:**

- "Use new" takes all details of the new row, not only one field. If that row has no phone, the invoice goes back
  to Needs Review.
- If a fix makes an invoice equal to a waiting conflict, the conflict closes by itself. It is shown under Resolved as
  "Same after a fix".
- An invoice with two problems can be fixed in two steps.

**About money and downloads:**

- The dashboard shows refunds without a minus, because the word already says it. In the invoice list every refund has a
  minus, so the rows add up.
- A list without a status filter shows the net total, because pending and cancelled money is not collected.
- The error report has only rejected rows. Conflicts are decided in the app.

## Known limitations

- There is only one kind of user (admin). There is no "forgot password" page and **no limit for wrong logins**, so choose
  a long password for the live admin.
- Only CSV files, not `.xlsx`. The limit is 5 MB and 10,000 rows.
- A rejected row cannot be fixed in the app. Correct it in the file and import the file again.
- A saved invoice can only be changed through Needs Review or Conflicts. There is no page to edit or delete an invoice.
- If a file goes back to an older version that was already decided, it is skipped as a duplicate and not shown as a new
  conflict. For example: INV-1002 was changed to 2,500, and a later file says 2,000 again.
- It is a desktop design, tested only in Chromium. In a narrow window the Needs Review form covers the list.
- The free plans of Render and Supabase can sleep, so the first page can be slow.