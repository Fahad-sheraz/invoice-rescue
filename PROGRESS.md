# Progress

A new chat can continue from here. Read `PROMPT.md` first, then this file, then `git log`.

## Done

- Project folders, design, sample file, fonts, pinned packages
- **Checkpoint 1** (tag `checkpoint-1`): cleaning, classifying, login, preview API, React pages Login, Import and
  Import Preview, tests, `screenshots/checkpoint-1-preview.png`, `EXPLAIN.md` part 1

## In progress

- Checkpoint 2: the backend is finished and tested. Now the React pages.

## Next step

- React pages: result, Conflicts, Needs Review, Dashboard, Invoices, History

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
