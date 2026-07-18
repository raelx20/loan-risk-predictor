def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(x, hi))


def compute_pps(asi, ics, fns, attempts):
    factor = max(0.7, 1 - 0.1 * (attempts - 1))
    return clamp((asi * 0.4 + ics * 0.3 + fns * 0.3) * factor)
