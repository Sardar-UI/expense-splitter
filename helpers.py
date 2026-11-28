import functools
from flask import redirect, session


def login_required(f):
    @functools.wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get("user_id") is None:
            return redirect("/login")
        return f(*args, **kwargs)
    return decorated_function


def simplify_debts(balances):
    """
    balances: dict {person_name: net_amount}
    مثبت یعنی طلبکار، منفی یعنی بدهکار
    خروجی: لیستی از (بدهکار, طلبکار, مبلغ)
    """
    creditors = [[name, amt] for name, amt in balances.items() if amt > 0.01]
    debtors = [[name, -amt] for name, amt in balances.items() if amt < -0.01]
    creditors.sort(key=lambda x: -x[1])
    debtors.sort(key=lambda x: -x[1])

    transactions = []
    i, j = 0, 0
    while i < len(debtors) and j < len(creditors):
        pay = min(debtors[i][1], creditors[j][1])
        transactions.append((debtors[i][0], creditors[j][0], round(pay, 2)))
        debtors[i][1] -= pay
        creditors[j][1] -= pay
        if debtors[i][1] < 0.01:
            i += 1
        if creditors[j][1] < 0.01:
            j += 1
    return transactions
