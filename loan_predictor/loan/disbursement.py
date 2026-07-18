def create_disbursement(loan_type, amount, year):
    if loan_type == 'Standard':
        return {
            'type': 'Full',
            'status': 'Active',
            'approved': amount,
            'released': amount,
            'remaining': 0,
            'schedule': [{'stage': 'Full', 'amount': amount, 'released': True}]
        }

    remaining_years = max(1, 5 - year)
    yearly = amount / remaining_years

    return {
        'type': 'Phased',
        'status': 'Active',
        'approved': amount,
        'released': 0,
        'remaining': amount,
        'schedule': [
            {'year': y, 'amount': round(yearly, 0), 'released': False}
            for y in range(year, 5)
        ]
    }


def release_next(disb, current_ASI, prev_ASI=None, missed=0):
    from .monitoring import evaluate_risk, apply_controls

    risk = evaluate_risk(current_ASI, prev_ASI, missed)
    disb = apply_controls(disb, risk)

    if disb['status'] == 'Paused':
        return 'Paused due to risk', disb, risk

    for s in disb['schedule']:
        if not s.get('released'):
            if current_ASI >= 0.65:
                s['released'] = True
                disb['released'] += s['amount']
                disb['remaining'] -= s['amount']
                break
            else:
                return 'Performance too low', disb, risk

    if disb['remaining'] <= 0:
        disb['status'] = 'Completed'

    return 'Installment released', disb, risk


def resume_if_improved(disb, current_ASI):
    if disb['status'] == 'Paused' and current_ASI >= 0.7:
        disb['status'] = 'Active'
        return 'Resumed'
    return 'No change'


def get_status(disb):
    return {
        'status': disb['status'],
        'released': disb['released'],
        'remaining': disb['remaining'],
        'progress_%': round((disb['released'] / disb['approved']) * 100, 2)
        if disb['approved'] > 0 else 0
    }
