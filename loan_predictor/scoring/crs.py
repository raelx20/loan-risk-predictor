def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(x, hi))


def compute_crs(credit_score, defaults):
    base = clamp((credit_score - 300) / 600)
    penalty = min(0.1 * defaults, 0.3)
    return clamp(base - penalty)
