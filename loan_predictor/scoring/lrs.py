def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(x, hi))


def compute_lrs(loans, income, emi):
    max_loans = max(income * 2, 100000)
    loan_score = 1 - clamp(loans / max_loans)

    if income > 0:
        emi_ratio = emi / (income / 12)
    else:
        emi_ratio = 1

    if emi_ratio <= 0.3:
        emi_score = 1
    else:
        emi_score = clamp(1 - (emi_ratio - 0.3) * 1.2)

    return clamp(loan_score * 0.6 + emi_score * 0.4)
