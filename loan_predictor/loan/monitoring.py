def evaluate_risk(current_ASI, prev_ASI=None, missed=0):
    flags = []
    if current_ASI < 0.6:
        flags.append('LOW')
    if prev_ASI and current_ASI < prev_ASI - 0.05:
        flags.append('DROP')
    if missed >= 2:
        flags.append('MISSED')

    level = 'Low' if len(flags) == 0 else 'Medium' if len(flags) == 1 else 'High'
    return {'flags': flags, 'level': level}


def apply_controls(disb, risk):
    if risk['level'] == 'Medium':
        for s in disb['schedule']:
            if not s.get('released'):
                s['amount'] = round(s['amount'] * 0.8, 0)
                break
    elif risk['level'] == 'High':
        disb['status'] = 'Paused'
    return disb
