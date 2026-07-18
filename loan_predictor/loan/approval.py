def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(x, hi))


def compute_decision_scores(fns, lrs, crs, asi, ics, pps):
    financial = fns * 0.5 + lrs * 0.3 + crs * 0.2
    potential = asi * 0.4 + ics * 0.2 + pps * 0.4
    return financial, potential


def decide_loan(financial, potential):
    if financial >= 0.65:
        return 'Approved (Financial)'
    elif potential >= 0.7:
        return 'Approved (Potential)'
    return 'Rejected'


def compute_max_loan(income, pps, ics):
    base = 500000
    amount = (base + income * 0.3 + base * pps * 0.5) * (1 + ics * 0.5)
    return round(max(50000, min(amount, 2000000)), 0)


def decide_loan_type(financial, potential):
    if financial >= 0.65:
        return 'Standard'
    elif potential >= 0.7:
        return 'Income-Based'
    return 'Not Eligible'
