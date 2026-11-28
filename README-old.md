# SplitEase 
#### Video Demo:  <https://youtu.be/NB8rFpI9xGk>
#### Description:
We started with a simple idea: a tool to log shared expenses (trips, roommates, friends) and automatically figure out who owes whom. From there we layered on features step by step: user login and registration, people management (add/edit/delete), expense logging with two split modes (equal or custom-per-person), automatic calculation of the simplest possible settlement plan, a two-step checkbox confirmation for marking debts as actually paid, email invoice reminders to debtors, full bilingual support (Persian and English), and a switchable dark/light theme.
app.py — The heart of the app. Every route (like /login, /add_expense, /settle) lives here. Core logic like calculating each person's balance (compute_balance), saving expense splits (save_expense_splits), and sending invoice emails (send_invoice_email) is all defined in this file.

helpers.py — Two utility functions: login_required, which makes sure a user is logged in before accessing protected pages, and simplify_debts, a smart algorithm that finds the minimum number of transactions needed to settle everyone up (instead of everyone paying everyone individually).

translations.py — A full dictionary of Persian/English translations for every piece of text on the site, plus the list of supported currencies.

schema.sql — The database blueprint. Five tables: users (accounts), people (people a user has added), expenses (logged expenses), expense_splits (each person's share of each expense), and settlements (actual recorded payments).

.env — A sensitive, hidden file holding the email address and Gmail App Password used to send invoices. It's never pushed to GitHub, which is why we also have a .gitignore.

templates/ folder — All the HTML pages: login/register, home (balances overview), people, add/edit expense, and settle up. They all inherit from a shared layout.html, which handles the top navigation bar and theming.

static/ folder — Contains style.css (all styling, including dark/light theme and card layouts) and script.js (client-side logic: opening/closing dropdown menus, comma-formatting numbers, toggling between equal/custom split modes).

Along the way, we ran into a couple of tricky-but-simple issues — like a folder accidentally getting created instead of a file (this happened with both edit_expense.html and .env). These were good reminders to always double-check with ls -la that what we created is actually what we think it is, rather than assuming.
At this point, the project is structurally complete — the last thing left is confirming that the email-sending feature works end to end.
