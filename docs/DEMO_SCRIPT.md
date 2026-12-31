# Demo: 5 minutes

## Before the demo

1. **Live site: open it 5 minutes before.** Render sleeps after 15 quiet minutes and needs about one minute to wake up.
   Supabase pauses after about 7 quiet days. Then open the Supabase dashboard and click **Resume project**.
2. **Start with an empty database**, so the numbers are the same as below (see the end of this page).
3. Have `sample/client-invoices.csv` ready.
4. Run the tests once and keep the window open, so you can show the result.

## The demo

| Time | Do | Say |
|---|---|---|
| 0:00 | Log in. | "This app imports messy invoice files without damaging the data." |
| 0:20 | **Import** → choose `client-invoices.csv`. | "First a preview. Nothing is saved yet." |
| 0:40 | Show **13 valid, 1 duplicate, 1 conflict, 5 rejected**. | "20 rows, and every row has a result. Row 14 has the letter O in the amount. We never guess." |
| 1:10 | Show the warnings. | "Ahmed Ali has the same phone as Ali Khan. So it is one customer, but the admin is told." |
| 1:25 | Click **Import 13 valid rows**. | "20 of 20 rows accounted for. The client gets an error report for the 5 rejected rows." |
| 1:45 | **Import** the same file again. Show **0 / 14 / 1 / 5**. Click **Finish import (0 new records)**. | "The same file again: 0 new records, and no second conflict." |
| 2:15 | **Dashboard**. Show net **Rs 19,050.50**. | "Net is paid minus refunds. Pending is separate, cancelled is not counted." |
| 2:35 | Click **View invoices** at **Cash**. | "Every total opens its invoices. 5 invoices, Rs 5,750.50." |
| 2:55 | **Conflicts**. Show both amounts. Click **Use new**. | "The old amount stays until the admin chooses. Both buttons look the same on purpose." |
| 3:20 | **Needs Review**. For INV-1005 type `0300-123`, then **Save fix**. | "The same rules as in the import. This phone is too short, so it is not saved." |
| 3:40 | Type `0307-1231234`, **Save fix**. | "Now it is saved, and it leaves the list." |
| 3:55 | **Dashboard** again: net is now **Rs 19,550.50**. | "500 more, because the new amount is 2,500 and not 2,000." |
| 4:05 | **Invoices** → **Export clean CSV**. Open the file. | "The clean file: 13 rows, one format for dates, phones and amounts." |
| 4:25 | **History** → **Imports**, then **Changes**. | "Every import and every change, with the old value, the new value, who and when." |
| 4:45 | Show the window with the tests. | "The tests check every rule and all these numbers, also in a real browser." |

**If something goes wrong:** the folder `docs/screenshots/` has a picture of every step.

## Empty the demo database safely

This deletes **all** invoices, the history **and the users**. Only do it with demo data, never with real client data.

**1. Check which database you will empty.** For your own computer the answer must be `localhost`.

```powershell
.venv\Scripts\python backend\manage.py shell -c "from django.conf import settings; print(settings.DATABASES['default']['HOST'])"
```

**2. Empty it.** Read the question and type `yes`.

```powershell
.venv\Scripts\python backend\manage.py flush
```

**3. Make the admin again.**

```powershell
.venv\Scripts\python backend\manage.py createsuperuser
```

For the live demo database, open a **new** PowerShell window and first run this line. Then do steps 1 to 3. In step 1 the
answer must now end with `supabase.com`. Close the window afterwards.

```powershell
$env:DATABASE_URL = Read-Host "Paste the Supabase address"
```