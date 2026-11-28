# 💸 SplitEase (Expense Splitter)

A bilingual (English / Persian) web app for logging shared expenses and instantly seeing who owes whom. Built for trips, roommates and friends, with a smart algorithm that settles everyone up in the **fewest possible transactions**.

> Final project for **CS50x**.

## ✨ Features

- 🔐 **User accounts**: registration and login, each user sees only their own data
- 👥 **People management**: add, edit and delete the people you split expenses with
- 🧾 **Expense logging** with two split modes:
  - **Equal split** between selected people
  - **Custom split** with a specific amount per person
- 🧮 **Automatic balances** showing what each person owes or is owed
- 🤝 **Minimum-transaction settlement**: a debt simplification algorithm that finds the smallest number of payments needed to settle everyone
- ✅ **Two-step settlement confirmation**: a checkbox flow to mark debts as actually paid
- 📧 **Email invoice reminders** sent to debtors
- 🌍 **Full bilingual UI**: English and Persian, with multiple currencies
- 🌗 **Dark / light theme** switcher

## 🛠️ Tech Stack

![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-000000?style=flat&logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat&logo=sqlite&logoColor=white)
![HTML5](https://img.shields.io/badge/HTML5-E34F26?style=flat&logo=html5&logoColor=white)
![CSS3](https://img.shields.io/badge/CSS3-1572B6?style=flat&logo=css3&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=flat&logo=javascript&logoColor=black)

- **Backend:** Python, Flask, Flask-Session, CS50 library
- **Database:** SQLite
- **Frontend:** Jinja2 templates, vanilla CSS and JavaScript

## ▶️ Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/Sardar-UI/expense-splitter.git
cd expense-splitter
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Copy the example file:

```bash
cp .env.example .env
```

Then edit `.env` and fill in:

| Variable | Description |
|---|---|
| `MAIL_USERNAME` | Gmail address used to send invoice emails |
| `MAIL_PASSWORD` | Gmail **App Password** (not your regular password) |

To create an App Password, enable 2-Step Verification on your Google account, then generate one at [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords).

> The `.env` file is ignored by Git and is never committed.

### 4. Create the database

```bash
sqlite3 expense.db < schema.sql
```

### 5. Run the app

```bash
flask run
```

Then open the address shown in the terminal.

## 📁 Project Structure

```
expense-splitter/
├── app.py             # Routes and core logic (balances, splits, invoice emails)
├── helpers.py         # login_required and the debt simplification algorithm
├── translations.py    # English/Persian text and supported currencies
├── schema.sql         # Database schema
├── requirements.txt   # Python dependencies
├── .env.example       # Template for environment variables
├── templates/         # Jinja2 HTML pages (shared layout.html)
└── static/
    ├── style.css      # Styling, dark/light theme, cards
    └── script.js      # Dropdowns, number formatting, split-mode toggle
```

## 🗄️ Database

Five tables defined in `schema.sql`:

| Table | Purpose |
|---|---|
| `users` | User accounts |
| `people` | People each user has added |
| `expenses` | Logged expenses |
| `expense_splits` | Each person's share of each expense |
| `settlements` | Recorded payments |

## 🧠 How Settlement Works

Instead of everyone paying everyone, `simplify_debts` in `helpers.py` computes each person's net balance and matches debtors with creditors, producing the **minimum number of transactions** needed to clear all debts.

## 👤 Author

**Sardar** · [LinkedIn](https://www.linkedin.com/in/sardar-satlikh-mohammadi) · [GitHub](https://github.com/Sardar-UI)
