import sys
sys.path.insert(0, r'C:\Personal\Project\Minor\Loan approval and disbursement system\loan_predictor')

import os
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, Response

from scoring import compute_asi, compute_fns, compute_crs, compute_ics, compute_lrs, compute_pps
from loan.approval import compute_decision_scores, decide_loan, compute_max_loan, decide_loan_type
from loan.disbursement import create_disbursement, release_next, resume_if_improved, get_status
from loan.monitoring import evaluate_risk
from loan.models import (ApplicantInput, ApplicationResponse, ScoresResponse,
                         DisbursementResponse, ReleaseRequest, ResumeRequest,
                         StatusResponse, RiskResponse, MonitorResponse)
from database import (init_db, save_application, save_scores, get_application,
                      get_scores, update_application_status, save_disbursement,
                      get_disbursement, save_risk_log)

app = FastAPI(title='Loan Approval Predictor', version='1.0.0')

# Static file dir for frontend
STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static')

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_methods=['*'],
    allow_headers=['*'],
)


@app.middleware("http")
async def no_cache(request: Request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


@app.on_event('startup')
def startup():
    init_db()


@app.get('/')
def index():
    return FileResponse(os.path.join(STATIC_DIR, 'index.html'))


@app.post('/api/applications', response_model=ApplicationResponse)
def create_application(input: ApplicantInput):
    asi = compute_asi(input.marks, input.exam, input.year)
    fns = compute_fns(input.income, input.family_size, input.expenses)
    crs = compute_crs(input.credit_score, input.defaults)
    ics = compute_ics(input.rank, input.placement)
    lrs = compute_lrs(input.existing_loans, input.income, input.emi)
    pps = compute_pps(asi, ics, fns, input.attempts)
    financial, potential = compute_decision_scores(fns, lrs, crs, asi, ics, pps)
    status = decide_loan(financial, potential)
    max_loan = compute_max_loan(input.income, pps, ics) if 'Approved' in status else 0
    loan_type = decide_loan_type(financial, potential)

    ml_prob = None
    ml_amount = None
    try:
        from ml.predict import predict
        ml_result = predict({
            'year': input.year, 'marks': input.marks, 'exam': input.exam,
            'attempts': input.attempts, 'income': input.income,
            'family_size': input.family_size, 'expenses': input.expenses,
            'credit_score': input.credit_score, 'defaults': input.defaults,
            'rank': input.rank, 'placement': input.placement,
            'existing_loans': input.existing_loans, 'emi': input.emi,
            'asi': asi, 'fns': fns, 'crs': crs, 'ics': ics, 'lrs': lrs, 'pps': pps
        })
        ml_prob = ml_result['ml_approval_prob']
        ml_amount = ml_result['ml_loan_amount']
    except Exception:
        pass

    app_data = input.model_dump()
    app_data['status'] = status
    app_id = save_application(app_data)

    scores = {'asi': asi, 'fns': fns, 'crs': crs, 'ics': ics, 'lrs': lrs,
              'pps': pps, 'financial': financial, 'potential': potential,
              'ml_approval_prob': ml_prob, 'ml_loan_amount': ml_amount}
    save_scores(app_id, scores)

    return ApplicationResponse(
        id=app_id, name=input.name, status=status,
        scores=ScoresResponse(**{k: round(v, 4) for k, v in scores.items() if k not in ('ml_approval_prob', 'ml_loan_amount')}),
        max_loan=max_loan, loan_type=loan_type,
        ml_approval_prob=ml_prob, ml_loan_amount=ml_amount
    )


@app.get('/api/applications/{app_id}')
def get_application_detail(app_id: int):
    app_data = get_application(app_id)
    if not app_data:
        raise HTTPException(status_code=404, detail='Application not found')
    scores = get_scores(app_id)
    return {**app_data, 'scores': scores}


@app.post('/api/disburse/{app_id}', response_model=DisbursementResponse)
def disburse(app_id: int):
    app_data = get_application(app_id)
    if not app_data:
        raise HTTPException(status_code=404, detail='Application not found')
    if 'Approved' not in app_data['status']:
        raise HTTPException(status_code=400, detail='Application not approved')

    scores = get_scores(app_id)
    max_loan = compute_max_loan(app_data['income'], scores['pps'], scores['ics'])
    amount = min(app_data['loan_amount_requested'], max_loan) if app_data['loan_amount_requested'] > 0 else max_loan
    loan_type = 'Standard' if 'Financial' in app_data['status'] else 'Income-Based'

    disb = create_disbursement(loan_type, amount, app_data['year'])
    save_disbursement(app_id, disb)

    return DisbursementResponse(
        application_id=app_id, loan_type=disb['type'],
        approved=disb['approved'], released=disb['released'],
        remaining=disb['remaining'], status=disb['status'],
        schedule=disb['schedule']
    )


@app.post('/api/release/{app_id}')
def release_installment(app_id: int, req: ReleaseRequest):
    disb = get_disbursement(app_id)
    if not disb:
        raise HTTPException(status_code=404, detail='No disbursement found')

    msg, disb, risk = release_next(disb, req.current_ASI, req.prev_ASI, req.missed)
    save_disbursement(app_id, disb)
    save_risk_log(app_id, risk, req.current_ASI, req.prev_ASI, req.missed)

    return {'message': msg, 'risk': risk, 'status': get_status(disb)}


@app.post('/api/resume/{app_id}')
def resume_disbursement(app_id: int, req: ResumeRequest):
    disb = get_disbursement(app_id)
    if not disb:
        raise HTTPException(status_code=404, detail='No disbursement found')

    msg = resume_if_improved(disb, req.current_ASI)
    save_disbursement(app_id, disb)

    return {'message': msg, 'status': get_status(disb)}


@app.get('/api/status/{app_id}', response_model=StatusResponse)
def get_disbursement_status(app_id: int):
    disb = get_disbursement(app_id)
    if not disb:
        raise HTTPException(status_code=404, detail='No disbursement found')

    s = get_status(disb)
    return StatusResponse(
        status=s['status'], released=s['released'],
        remaining=s['remaining'], progress_percent=s['progress_%']
    )


@app.get('/api/monitor/{app_id}', response_model=MonitorResponse)
def monitor_risk(app_id: int):
    app_data = get_application(app_id)
    if not app_data:
        raise HTTPException(status_code=404, detail='Application not found')

    scores = get_scores(app_id)
    disb = get_disbursement(app_id)

    risk = evaluate_risk(scores['asi'])
    disb_status = disb['status'] if disb else 'No disbursement'

    if risk['level'] == 'High':
        rec = 'Recommend pausing disbursement and reviewing applicant performance'
    elif risk['level'] == 'Medium':
        rec = 'Monitor closely, consider reducing next installment'
    else:
        rec = 'Applicant performing well, continue normal disbursement'

    return MonitorResponse(
        application_id=app_id, risk=RiskResponse(**risk),
        disbursement_status=disb_status, recommendation=rec
    )


@app.get('/api/ml-predict/{app_id}')
def ml_vs_rule(app_id: int):
    app_data = get_application(app_id)
    if not app_data:
        raise HTTPException(status_code=404, detail='Application not found')

    scores = get_scores(app_id)

    try:
        from ml.predict import predict
        ml_result = predict({
            'year': app_data['year'], 'marks': app_data['marks'],
            'exam': app_data['exam'], 'attempts': app_data['attempts'],
            'income': app_data['income'], 'family_size': app_data['family_size'],
            'expenses': app_data['expenses'], 'credit_score': app_data['credit_score'],
            'defaults': app_data['defaults'], 'rank': app_data['rank'],
            'placement': app_data['placement'], 'existing_loans': app_data['existing_loans'],
            'emi': app_data['emi'], 'asi': scores['asi'], 'fns': scores['fns'],
            'crs': scores['crs'], 'ics': scores['ics'], 'lrs': scores['lrs'],
            'pps': scores['pps']
        })
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'ML models not available: {e}')

    return {
        'rule_based': {
            'status': app_data['status'],
            'financial': scores['financial'],
            'potential': scores['potential']
        },
        'ml_based': ml_result,
        'recommendation': 'Approved' if ml_result['ml_approval_prob'] >= 0.5 else 'Rejected'
    }


# Mount static files AFTER all routes (FastAPI resolves mounts before routes)
app.mount('/static', StaticFiles(directory=STATIC_DIR), name='static')


if __name__ == '__main__':
    import uvicorn
    import webbrowser
    import threading

    def open_browser():
        webbrowser.open('http://localhost:8000')

    threading.Timer(1.5, open_browser).start()
    uvicorn.run(app, host='0.0.0.0', port=8000)
