# Progress

A new chat can continue from here. Read `PROMPT.md` first, then this file, then `git log`.

## Done

- Project folders, design, sample file, fonts, pinned packages
- **Checkpoint 1** (tag `checkpoint-1`): cleaning, classifying, login, preview API, React pages Login, Import and
  Import Preview, tests, `docs/screenshots/checkpoint-1-preview.png`, `EXPLAIN.md` part 1

- **Checkpoint 2** (tag `checkpoint-2`): database, import, Conflicts, Needs Review, Dashboard, Invoices, History,
  both downloads, tests for all of it, screenshots of every page, `EXPLAIN.md` part 2

- **Checkpoint 3** (tag `checkpoint-3`): README, DEMO_SCRIPT, CLIENT_UPDATE, FINAL_CHECK, files for Render and Supabase,
  the final check of section 13

## In progress

- Nothing. The app is finished on this computer.

## Next step

- Going live, together with the student: GitHub, Supabase, Render. Follow "Put the app online" in `README.md`, one step at
  a time. Never ask for a password or a key in the chat.
- After the first deploy: check the live site and run the `curl.exe` test for the Supabase Data API.

## Important decisions

- Django 5.2 LTS, React Router 7 (Node is 22.14), Tailwind 4, fonts stored inside the app.
- `SessionLogin` stays in its own file `session_login.py`. In `login.py` it caused a circular import.
- A quote mark in the wrong place stops the whole file, because the rows after it cannot be read safely.
- The design has spacing names `sm` and `md`. In Tailwind 4 they make `max-w-sm` 8px and `max-w-md` 12px wide.
  Use `max-w-[24rem]` and `max-w-[28rem]`.
- The local database is called `invoice_rescue`. The password is only in `.env`.
- Browser tests need the built pages: run `npm run build` in `frontend/` before `pytest`.
- `pytest --save-screenshots` makes new pictures. Do not overwrite `checkpoint-1-preview.png` after Checkpoint 1.
- To run two groups of tests at the same time, give each its own test database: `TOX_PARALLEL_ENV=name pytest ...`
- The error report has only the rejected rows. Conflicts are solved in the app, not in the file.
- The list of refunds shows a minus in every row, the dashboard card "Refunds" shows the number without a minus.
- Saving uses one PostgreSQL lock (`one_save_at_a_time` in `saved_data.py`), so two imports cannot mix.
- If a fix makes an invoice equal to a waiting conflict, that conflict closes by itself ("Same after a fix").
- A customer without any invoice left is removed. All client data stays in the invoices and in the import rows.
- Start the app with the built pages on port 8000 (like the live server). Vite on port 5173 is only for changing React code.
- Vite keeps a few connections to Django open (`vite.config.js`). Without that, it sometimes lost a request on Windows.
- Render: the free plan has no shell and no pre-deploy command, so `build.sh` runs the migrations, and the live admin is
  made from the student's computer.
- `protect_tables` runs after every migrate and closes all tables for other database users (Supabase Data API).
