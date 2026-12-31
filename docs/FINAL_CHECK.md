# Final check

Every requirement of `PROMPT.md`, and where the proof is. Test files are in `backend/invoices/tests/`, pictures in
`docs/screenshots/`. "Final run" means: the real app with an empty local database, used by a script in a real browser.

| # | Requirement | State | Proof |
|---|---|---|---|
| **2** | **Technology** | | |
| 2.1 | React + Vite + JavaScript + React Router + Tailwind, Django + DRF, PostgreSQL, pinned versions | done | `requirements.txt`, `package-lock.json` |
| 2.2 | `cleaning`, `classify`, `importer`, `totals`, `views` are separate. All rules are in Django. | done | `backend/invoices/services/`, `backend/invoices/api/` |
| **3** | **Cleaning rules** | | |
| 3.1 | Text, invoice number, name, email | done | `test_cleaning.py` |
| 3.2 | Phone: all 5 formats, saved as `+923...`, wrong ones refused | done | `test_every_way_to_write_a_phone...`, `test_wrong_phone_is_refused` |
| 3.3 | Date: 3 formats, day first, a date that does not exist is refused | done | `test_good_dates`, `test_a_date_that_does_not_exist...` |
| 3.4 | Amount: all formats, Decimal, letter O, unclear comma, only refunds negative | done | `test_good_amounts`, `test_bad_amounts...`, `test_only_a_refund...` |
| 3.5 | Payment method and status | done | `test_payment_methods`, `test_statuses` |
| 3.6 | File: encodings, not a CSV, empty, missing columns, wrong number of columns, empty lines, row numbers, limits | done | `test_csv_file.py`, `import-bad-file.png` |
| 3.7 | All problems of a row are shown together | done | `test_all_problems_of_one_row...` |
| **4** | **Valid, duplicate, conflict, rejected** | | |
| 4.1 | The four results, from top to bottom | done | `test_classify.py` |
| 4.2 | Known versions: no false conflict after a fix or a decision | done | `test_same_file_again_...` (4 tests) |
| 4.3 | An open conflict is not created twice | done | `test_same_file_again_while_the_conflict_is_open` |
| 4.4 | One customer: phone first, then email; every invoice keeps its name | done | `test_classify.py`, part "One customer" |
| **5** | **Preview and import** | | |
| 5.1 | The preview saves nothing | done | `test_preview_leaves_the_database_unchanged` |
| 5.2 | The file is checked again; other counts → nothing saved, new preview | done | `test_if_the_counts_changed...`, `test_if_someone_else_imported_first...` |
| 5.3 | One transaction, `invoice_no` unique | done | `test_if_saving_fails_in_the_middle...`, `models.py` |
| 5.4 | Every row is stored; the counts add up | done | `test_every_row_is_stored...`, database rule `every_row_is_counted` |
| 5.5 | "Finish import (0 new records)" | done | `import-again-preview.png` |
| 5.6 | Error report from the result page and from History | done | `test_exports.py`, `test_error_report_from...` |
| **6** | **Conflicts, Needs Review, History** | | |
| 6.1 | Side by side, only differences have a colour, both buttons the same | done | `test_conflicts`, `conflicts-open.png` |
| 6.2 | Resolved tab: decision, who, when | done | `conflicts-resolved-kept-old.png`, `conflicts-resolved-used-new.png` |
| 6.3 | Fix phone and zero amount with the same rules, "Amount is really 0", note | done | `test_reviews.py`, `needs-review-*.png` |
| 6.4 | A phone of another customer links the invoice | done | `test_a_phone_of_an_existing_customer...` |
| 6.5 | Imports and Changes, no way to edit history, Asia/Karachi | done | `test_history.py`, `history-*.png` |
| **7** | **Dashboard, invoices, export** | | |
| 7.1 | Money rules only in `totals.py`; net by method and month | done | `test_totals.py` |
| 7.2 | Every total is a link and equals its invoices | done | `test_every_dashboard_total_equals...`, `test_dashboard_numbers_and_links` |
| 7.3 | Search, filters together, page numbers above 50 rows | done | `test_search`, `test_pages_of_50_rows`, `test_page_numbers` |
| 7.4 | Clean export; importing it again changes nothing | done | `test_importing_our_own_export...` |
| 7.5 | Safe CSV files | done | `test_text_that_excel_could_run...`, `test_normal_values_stay...` |
| **8** | **Login and security** | | |
| 8.1 | Session login, CSRF, every API needs a login | done | `test_login.py`, `test_security.py` |
| 8.2 | Secrets only from environment variables, none in the Git history | done | searched the whole history for the real values from `.env`: not found |
| 8.3 | `DEBUG` off and secure cookies when live | done | `settings.py`; tried on this computer with `DEBUG=False` |
| **9** | **Design** | | |
| 9.1 | 9 pages look like the design at 1280 px | done | compared by eye with every `screen.png`; differences below |
| 9.2 | The 6 design mistakes are fixed | done | screenshots, `test_all_pages.py` |
| 9.3 | Missing parts, loading, empty and error messages, labels, keyboard, no double click | done | `test_empty_pages...`, `test_when_the_server_is_gone...`, `test_a_double_click...` |
| **10** | **Three checkpoints with tags and small commits** | done | `git log`, `git tag` |
| **11** | **All exact numbers** | done | `test_import.py`, `test_totals.py`, final run |
| **12** | **Going live** | | |
| 12.1 | Build files, steps, demo script, client message | done | `render.yaml`, `build.sh`, `README.md` |
| 12.2 | Tables cannot be read through the Supabase Data API | done in code, **not tested on Supabase** | `test_the_database_shows_nothing_to_other_users` |
| 12.3 | The live website | **not done** | needs your accounts |

## Small differences from the design, on purpose

- The Invoices filters are a little wider, because the arrow has its own space and the longest choice must fit.
- In the invoice list, refunds are red with a minus, like the minus amount on the dashboard.
- The count cards on the result page are 2 pixels lower than in the picture, because they are the same component as in
  the preview.
- "The old amount stays until you choose" says "details" if something other than the amount is different.

## Not tested

- The deploy itself: `build.sh` and Gunicorn run on Linux, and this computer has Windows. The Linux packages are in
  `package-lock.json`, and the steps were each tried on Windows.
- The app was only tried in Chromium, at 1280 pixels wide. It is a desktop design.
