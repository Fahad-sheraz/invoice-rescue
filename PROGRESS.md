# Progress

A new chat can continue from here. Read `PROMPT.md` first, then this file, then `git log`.

## Done

- Project folders, design, sample file, fonts, pinned packages
- Backend for the preview: cleaning, CSV reading, classifying, login API, preview API
- Tests for every cleaning rule, the file rules, duplicates, conflicts, login and preview

## In progress

- Checkpoint 1: React pages Login, Import and Import Preview

## Next step

- Build the 3 pages, save `screenshots/checkpoint-1-preview.png`, tag `checkpoint-1`

## Important decisions

- Django 5.2 LTS, React Router 7 (Node is 22.14), Tailwind 4, fonts stored inside the app.
- `SessionLogin` stays in its own file `session_login.py`. In `login.py` it caused a circular import.
- A quote mark in the wrong place stops the whole file, because the rows after it cannot be read safely.
- The design has spacing names `sm` and `md`. In Tailwind 4 they make `max-w-sm` 8px and `max-w-md` 12px wide.
  Use `max-w-[24rem]` and `max-w-[28rem]`.
- The local database is called `invoice_rescue`. The password is only in `.env`.
