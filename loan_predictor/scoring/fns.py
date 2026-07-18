def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(x, hi))


def compute_fns(income, family_size, expenses):
    family_size = max(family_size, 1)
    income_pc = income / family_size
    need = 1 - clamp(income_pc / 2000000)
    expense_ratio = expenses / income if income > 0 else 1
    expense_score = clamp(expense_ratio, 0, 1.5) / 1.5
    return clamp(need * 0.7 + expense_score * 0.3)
