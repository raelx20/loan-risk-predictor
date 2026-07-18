import requests
import json

BASE = 'http://127.0.0.1:8000'


def test_full_flow():
    print('=== Test: Full Application Flow ===')

    app_data = {
        'name': 'Priya Sharma',
        'year': 2,
        'marks': 85,
        'exam': 82,
        'attempts': 1,
        'income': 400000,
        'family_size': 4,
        'expenses': 300000,
        'credit_score': 700,
        'defaults': 0,
        'rank': 50,
        'placement': 85,
        'existing_loans': 0,
        'emi': 0,
        'loan_amount_requested': 800000
    }

    r = requests.post(BASE + '/api/applications', json=app_data)
    assert r.status_code == 200, 'Create failed: ' + r.text
    result = r.json()
    print('Application #' + str(result['id']) + ': ' + result['status'])
    print('  ASI=' + str(round(result['scores']['asi'], 3)) + ', FNS=' + str(round(result['scores']['fns'], 3)))
    print('  Max Loan: ' + str(int(result['max_loan'])))
    assert 'Approved' in result['status']

    app_id = result['id']

    r = requests.post(BASE + '/api/disburse/' + str(app_id))
    assert r.status_code == 200, 'Disburse failed: ' + r.text
    disb = r.json()
    print('  Disbursement: ' + disb['loan_type'] + ', Released: ' + str(int(disb['released'])))

    r = requests.post(BASE + '/api/release/' + str(app_id), json={'current_ASI': 0.75})
    assert r.status_code == 200
    rel = r.json()
    print('  Release: ' + rel['message'] + ', Risk: ' + rel['risk']['level'])

    r = requests.get(BASE + '/api/status/' + str(app_id))
    assert r.status_code == 200
    status = r.json()
    print('  Status: ' + status['status'] + ', Progress: ' + str(status['progress_percent']) + '%')

    r = requests.get(BASE + '/api/monitor/' + str(app_id))
    assert r.status_code == 200
    monitor = r.json()
    print('  Risk: ' + monitor['risk']['level'] + ', Rec: ' + monitor['recommendation'])

    print('\n=== Test: Low ASI Risk ===')
    r = requests.post(BASE + '/api/release/' + str(app_id), json={'current_ASI': 0.5})
    rel = r.json()
    print('  Release with low ASI: ' + rel['message'])

    print('\n=== Test: Pause on High Risk ===')
    r = requests.post(BASE + '/api/release/' + str(app_id), json={'current_ASI': 0.4, 'missed': 3})
    rel = r.json()
    print('  Release with high risk: ' + rel['message'] + ', Risk: ' + str(rel['risk']))

    print('\n=== Test: Resume ===')
    r = requests.post(BASE + '/api/resume/' + str(app_id), json={'current_ASI': 0.75})
    res = r.json()
    print('  Resume: ' + res['message'])

    print('\n=== Test: ML Prediction ===')
    r = requests.get(BASE + '/api/ml-predict/' + str(app_id))
    if r.status_code == 200:
        ml = r.json()
        print('  Rule-based: ' + ml['rule_based']['status'])
        print('  ML prob: ' + str(round(ml['ml_based']['ml_approval_prob'] * 100, 2)) + '%')
        print('  ML loan: ' + str(int(ml['ml_based']['ml_loan_amount'])))
    else:
        print('  ML not available: ' + r.text)

    print('\n=== All Tests Passed ===')


if __name__ == '__main__':
    test_full_flow()
