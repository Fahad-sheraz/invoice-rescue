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
| `invoices/services/cleaning.py` | One small function for each value: phone, date, amount, email, method, status. No database. |
| `invoices/services/csv_file.py` | Turns the uploaded file into rows. Stops if the whole file is bad. |
| `invoices/services/classify.py` | Decides for each row: valid, duplicate, conflict or rejected. |
| `invoices/services/customers.py` | Decides which invoices belong to one customer. |
| `invoices/services/importer.py` | Puts the steps together: read, clean, classify. |
| `invoices/services/formatting.py` | Writes values for people, for example `Rs 1,250.50`. |
| `invoices/api/serializers.py` | Turns the result into JSON for React. |
| `invoices/api/views.py` | The API. No business rules here. |
| `invoices/api/login.py`, `session_login.py` | Login, logout, and how the API knows who is logged in. |
| `invoices/api/request_data.py` | Reads text that the browser sends, safely. |
| `conftest.py`, `invoices/tests/` | The tests. `tests/browser/` opens the real pages in a real browser. |

**Frontend (React), folder `frontend/src/`**

| File | What it does |
|---|---|
| `App.jsx` | All page addresses. Asks Django who is logged in, and sends visitors without a login to `/login`. |
| `utils/api.js` | Every request to Django goes through this file. It sends the CSRF token and stops after 10 seconds. |
| `utils/format.js` | Shows dates and money in our style. |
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

---

# Checkpoint 2: the full app

## What each new file does

**Backend, folder `backend/invoices/`**

| File | What it does |
|---|---|
| `models.py` | The database tables: customers, imports, rows, invoices, versions, conflicts, changes. |
| `migrations/` | Made by Django from `models.py`. It creates the tables. |
| `services/saved_data.py` | Reads what is already saved. Also has the lock, so only one person saves at a time. |
| `services/importer.py` | Now also saves an import: everything or nothing. |
| `services/changes.py` | The only place that changes a saved invoice. It always writes the history too. |
| `services/conflicts.py` | Saves the decision "Keep old" or "Use new". |
| `services/reviews.py` | Needs Review: checks and saves a fix. |
| `services/filters.py` | One function that finds invoices. The dashboard, the list and the export all use it. |
| `services/totals.py` | All money calculations. |
| `services/exports.py` | Makes the two CSV downloads. |

**Frontend, folder `frontend/src/`**

| File | What it does |
|---|---|
| `hooks/useLoad.js` | Loads data for a page. Ignores an old answer that arrives too late. |
| `components/Loaded.jsx` | Shows grey boxes, an error with "Try again", or the page. |
| `components/Layout.jsx` | The sidebar and the page. Loads the small numbers in the sidebar. |
| `components/Tabs, Pagination, SidePanel, Field, Money, SearchBox, DownloadButton, EmptyNote` | Shared parts. |
| `pages/` | One file for each page: result, Dashboard, Conflicts, Needs Review, Invoices, History. |

## The database tables

- **Customer**: name, phone, email. A phone can be there only once.
- **Invoice**: the clean data. `invoice_no` can be there only once.
- **ImportRun**: one import of one file, with its four counts.
- **ImportRow**: every row of every import, with the original text, the result and the reason.
- **InvoiceVersion**: the fingerprints of the versions we already know.
- **Conflict**: a new version that waits for a decision, and later the decision, who and when.
- **Change**: the history. Old value, new value, who, when, note.

## How the data moves

**Import:** React sends the same file again, with the four counts that the admin saw. Django takes the lock,
checks the file again, and compares the counts. If they are different, nothing is saved and the admin sees the new
preview. If they are the same, it saves the import, all rows, customers, invoices and conflicts in one transaction.

**Dashboard:** `totals.py` asks `filters.py` for the invoices and adds them up. Each link opens the Invoices page
with the same filter in the address. That page asks the same function, so the numbers always match.

**A fix or a decision:** goes through `changes.py`. It saves the new value, writes the history, and remembers the
new version.

## My 2-minute talk

> After the preview, the admin clicks Import. The whole import is one transaction. If something fails in the
> middle, the database goes back, as if nothing happened. I have a test for that.
>
> The most interesting part is importing the same file twice. For every invoice I save the fingerprint of each version
> we have dealt with. If I fix a phone number today and import the old file again tomorrow, the old version is
> still known. So it is a duplicate, not a false conflict.
>
> A conflict never overwrites anything. The admin sees both versions side by side, and only the different field has
> a colour. Both buttons look the same, because the app should not push the admin to one answer.
>
> All money is in one file, `totals.py`. Net collected is paid minus refunds. Pending is separate. Cancelled is
> not counted. Every total on the dashboard is a link to its invoices, and a test checks that each total is equal
> to the sum of the rows behind the link.
>
> Every change is in the history: old value, new value, who and when. The app has no button and no API to
> change history.

## 5 questions the reviewer may ask

**1. What happens if two people import the same file at the same moment?**
Saving uses a lock in PostgreSQL. The second one waits, then Django checks the file again. The counts are different
now, so nothing is saved and the admin sees a new preview. Also, `invoice_no` is unique in the database.

**2. Why do you send the file again, and not save it during the preview?**
The preview must save nothing. Also the data can change between the preview and the click, so we must check again.

**3. Why is a refund stored as a positive number?**
`(500)` and `500` with status refunded mean the same. If one was negative and one positive, they would look like a
conflict. The status says that it is a refund, and `totals.py` subtracts it.

**4. How can you be sure that no row is lost?**
Every row is saved in ImportRow with its original text. The database also has a rule: imported + skipped + conflicts +
rejected must be equal to the total. If not, the import is refused.

**5. Why is there a `'` in front of some texts in the CSV?**
A text like `=HYPERLINK(...)` would run as a formula in Excel. The `'` stops that. When we import our own file
again, `cleaning.py` takes the `'` away.

---

# Checkpoint 3: proof and going live

## What each new file does

| File | What it does |
|---|---|
| `build.sh` | Render runs it for every deploy: build React, install Python packages, collect the files, update the tables. |
| `render.yaml` | Tells Render how to build and start the app. No secrets inside. |
| `.python-version`, `.node-version` | The versions that Render must use. The same as on my computer. |
| `management/commands/protect_tables.py` | Closes all tables for other database users. A second lock next to the setting in Supabase. |
| `README.md` | Setup, tests, going live, assumptions. |
| `docs/DEMO_SCRIPT.md` | The 5-minute demo. |
| `docs/CLIENT_UPDATE.md` | The message for the client. |
| `docs/FINAL_CHECK.md` | Every requirement and where the proof is. |

## How the data moves on the live server

1. The browser opens the Render address, always with https.
2. Django sends the built React pages. WhiteNoise does this, so one service is enough.
3. React asks the API on the same address. The login cookie is sent only over https.
4. Django talks to Supabase through the "Session pooler", with an encrypted connection.

## The libraries, and why

| Library | Why |
|---|---|
| Django, Django REST Framework | the backend and the API |
| psycopg | talks to PostgreSQL |
| dj-database-url | turns `DATABASE_URL` into Django settings |
| python-dotenv | reads `.env` on my computer |
| whitenoise | Django can serve the React files, so we need only one service |
| gunicorn | runs Django on the live server. `runserver` is only for development. |
| pytest, pytest-django, pytest-playwright | tests, also in a real browser |
| React, React Router, Vite, Tailwind CSS | the pages, the addresses, the build and the style |

## My 2-minute talk

> The app runs as one service on Render. During a deploy, `build.sh` builds React and updates the database. If one step
> fails, the old version stays online.
>
> There are no passwords in the code. They come from environment variables. On my computer they are in `.env`, and Git
> ignores that file.
>
> The database is on Supabase. Supabase can show tables on the internet through its Data API. We do not need it, so it
> is off. I also added a second lock: row level security without any rule. Then only the owner of the tables, our Django app,
> can see the rows. A test makes another database user and checks that this user sees nothing.
>
> The tests check every cleaning rule, all numbers for the client's file, and the real pages in a browser. For example, one
> test clicks every link on the dashboard and adds up the rows behind it. The tests refuse to run on a database that is not on
> my computer, so they can never delete live data.

## 5 questions the reviewer may ask

**1. Why one service and not two?**
It is simpler and cheaper. React and the API have the same address, so we do not need open CORS rules.

**2. What is CSRF, and how do you stop it?**
Another website could try to send a form to our app with my login. Django gives the browser a secret token. React sends it
with every change. Another website cannot read it, so its request is refused.

**3. Why does the browser test need the built pages?**
It tests what the client gets: the built React files, served by Django.

**4. What is not perfect yet?**
There is no limit for wrong logins and no "forgot password" page. On the free plan, the first visitor waits about a minute.

**5. How do you add a new cleaning rule?**
Change one function in `cleaning.py` and add an example in `test_cleaning.py`. Preview, import and Needs Review all use
the same function.

---

# After the review: page addresses, loading and ngrok

## What was wrong, and why

| Problem | Cause |
|---|---|
| "Loading…" at the top left, sometimes forever | The whole app waited for one answer (who is logged in?), and a request had no time limit. |
| Login had no address of its own | The login form was drawn over any page. The address did not change. |
| Log out after the login was over showed an error | "You are not logged in" was handled like a crash. |
| A wrong address opened the dashboard | A rule sent every unknown address there, without a message. |
| Refresh on the preview gave no message | The page went to Import, but did not say why. |
| Refresh on page 3 of a list went back to page 1 | The page number was only in the memory of React, not in the address. |
| White page on ngrok after a new build | With `DEBUG` off, Django read the files from `backend/staticfiles`. The new files were only in `frontend/dist`. |

## What each new file does

| File | What it does |
|---|---|
| `utils/loginAddress.js` | Makes `/login?next=...`, and checks that "next" is a page of this app. |
| `hooks/usePageNumber.js` | Keeps the page number of a list in the address (`?page=3`). |
| `hooks/useIsSlow.js` | Says "slow" after 300 ms. |
| `components/Placeholder.jsx` | The grey boxes for cards and tables. |
| `components/RequestError.jsx` | An error message, with "Try again" if the server was the problem. |
| `pages/NotFoundPage.jsx` | "Page not found", with a link to the dashboard. |
| `tests/browser/test_page_addresses.py` | Login, next, log out, unknown pages, Refresh, Back and Forward. |
| `tests/browser/test_loading.py` | A slow, broken or missing server. It uses a false clock, so the tests do not wait 10 real seconds. |

## How it works now

**Opening a page:** the browser remembers only "I was logged in" (no name, no secret). If yes, the sidebar and the title
are there at once, and the page asks Django for its data. If Django answers 401, the login is over, and React opens
`/login?next=<that page>`. After the login the admin is back on the same page with the same filters.

**Loading:**

1. Until React has started, a small circle turns in the middle of the page (`index.html`).
2. Then the sidebar and the title stay visible. After 300 ms, grey boxes show the shape of the page.
3. After 10 seconds, or if the request fails, there is an error with "Try again".

**An import without an answer:** maybe Django saved it, maybe not. The page says so. "Try again" is safe, because Django
compares the counts again. If the first try was saved, the second one saves nothing and shows the new numbers.

**ngrok:** `WHITENOISE_USE_FINDERS` in `settings.py` lets Django read the new React files directly. Django looks for
files only when it starts, so **restart the server after every build**.

In `.env`, the ngrok address must be in `ALLOWED_HOSTS` (only the name) and in `CSRF_TRUSTED_ORIGINS` (with `https://`).
For a public link `DEBUG` must be `False`, because error pages with `DEBUG=True` show code and settings to strangers.
Then open the app only with the ngrok address: `localhost` does not work, because Django asks for https. The tests need
`DEBUG=True`. For that, run `$env:DEBUG="True"` in the PowerShell window where you start the tests.

## My 2-minute talk

> My reviewer found problems with addresses and loading. I first repeated each one in a real browser, to find the cause.
>
> The biggest cause was one question at the start: who is logged in? The whole app waited for the answer, without a time
> limit. Now nothing waits for it. The browser remembers that I was logged in, so the page is there at once. That is only
> for the look. Django still checks the login for every request.
>
> Login is now a real address. If I open a page without a login, the address of that page goes into "next", and I come
> back to it later. I only accept a page of my own app there. Otherwise someone could send a link that opens a bad
> website after the login.
>
> For loading I use grey boxes, but only after 300 milliseconds, because boxes for a very short time would only flicker.
> After 10 seconds there is an error and a button to try again.

## 5 questions the reviewer may ask

**1. Why is it dangerous to accept any "next"?**
A stranger could send `/login?next=//evil.com`. The admin logs in on our real page and then lands on a false website that
asks for the password again. The browser itself reads the address for us, so tricks like `/\evil.com` are found too.

**2. Can someone change "was logged in" in the browser and see data?**
No. They see an empty page frame for a moment. Every API asks Django for the login and answers 401.

**3. Why does an expired login open `/login?next=...`, but "Log out" only `/login`?**
With an expired login the admin wants to continue the work. After "Log out" the work is finished.

**4. Why does a refresh on the preview not show the preview again?**
The preview saves nothing, and the browser forgets a chosen file after a refresh. So we ask for the file again.

**5. Is 10 seconds enough for a big file?**
Usually, but I did not measure it with 10,000 rows on a slow connection. The limit is one number in `utils/api.js`: `MAX_WAIT`.
