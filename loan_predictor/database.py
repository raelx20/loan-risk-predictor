import sqlite3
import json
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'loan_app.db')


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS applications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        year INTEGER,
        marks REAL,
        exam REAL,
        attempts INTEGER DEFAULT 1,
        income REAL,
        family_size INTEGER DEFAULT 1,
        expenses REAL,
        credit_score REAL DEFAULT 300,
        defaults INTEGER DEFAULT 0,
        rank INTEGER DEFAULT 1000,
        placement REAL DEFAULT 60,
        existing_loans REAL DEFAULT 0,
        emi REAL DEFAULT 0,
        loan_amount_requested REAL DEFAULT 0,
        status TEXT DEFAULT 'Pending',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS scores (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        application_id INTEGER UNIQUE,
        asi REAL, fns REAL, crs REAL, ics REAL, lrs REAL, pps REAL,
        financial REAL, potential REAL,
        ml_approval_prob REAL,
        ml_loan_amount REAL,
        FOREIGN KEY (application_id) REFERENCES applications(id)
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS disbursements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        application_id INTEGER UNIQUE,
        loan_type TEXT,
        approved_amount REAL,
        released REAL DEFAULT 0,
        remaining REAL DEFAULT 0,
        status TEXT DEFAULT 'Active',
        schedule_json TEXT,
        FOREIGN KEY (application_id) REFERENCES applications(id)
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS risk_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        application_id INTEGER,
        flags TEXT,
        level TEXT,
        asi_current REAL,
        asi_previous REAL,
        missed INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (application_id) REFERENCES applications(id)
    )''')

    conn.commit()
    conn.close()


def save_application(data):
    conn = get_conn()
    c = conn.cursor()
    c.execute('''INSERT INTO applications
        (name, year, marks, exam, attempts, income, family_size, expenses,
         credit_score, defaults, rank, placement, existing_loans, emi, loan_amount_requested, status)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
        (data['name'], data['year'], data['marks'], data['exam'], data['attempts'],
         data['income'], data['family_size'], data['expenses'], data['credit_score'],
         data['defaults'], data['rank'], data['placement'], data['existing_loans'],
         data['emi'], data['loan_amount_requested'], data['status']))
    app_id = c.lastrowid
    conn.commit()
    conn.close()
    return app_id


def save_scores(app_id, scores):
    conn = get_conn()
    c = conn.cursor()
    c.execute('''INSERT INTO scores
        (application_id, asi, fns, crs, ics, lrs, pps, financial, potential,
         ml_approval_prob, ml_loan_amount)
        VALUES (?,?,?,?,?,?,?,?,?,?,?)''',
        (app_id, scores['asi'], scores['fns'], scores['crs'], scores['ics'],
         scores['lrs'], scores['pps'], scores['financial'], scores['potential'],
         scores.get('ml_approval_prob'), scores.get('ml_loan_amount')))
    conn.commit()
    conn.close()


def get_application(app_id):
    conn = get_conn()
    c = conn.cursor()
    c.execute('SELECT * FROM applications WHERE id=?', (app_id,))
    row = c.fetchone()
    conn.close()
    return dict(row) if row else None


def get_scores(app_id):
    conn = get_conn()
    c = conn.cursor()
    c.execute('SELECT * FROM scores WHERE application_id=?', (app_id,))
    row = c.fetchone()
    conn.close()
    return dict(row) if row else None


def update_application_status(app_id, status):
    conn = get_conn()
    c = conn.cursor()
    c.execute('UPDATE applications SET status=? WHERE id=?', (status, app_id))
    conn.commit()
    conn.close()


def save_disbursement(app_id, disb):
    conn = get_conn()
    c = conn.cursor()
    c.execute('''INSERT OR REPLACE INTO disbursements
        (application_id, loan_type, approved_amount, released, remaining, status, schedule_json)
        VALUES (?,?,?,?,?,?,?)''',
        (app_id, disb['type'], disb['approved'], disb['released'],
         disb['remaining'], disb['status'], json.dumps(disb['schedule'])))
    conn.commit()
    conn.close()


def get_disbursement(app_id):
    conn = get_conn()
    c = conn.cursor()
    c.execute('SELECT * FROM disbursements WHERE application_id=?', (app_id,))
    row = c.fetchone()
    conn.close()
    if row:
        d = dict(row)
        d['schedule'] = json.loads(d['schedule_json'])
        d['approved'] = d['approved_amount']
        del d['schedule_json']
        del d['approved_amount']
        return d
    return None


def save_risk_log(app_id, risk, asi_current, asi_previous, missed):
    conn = get_conn()
    c = conn.cursor()
    c.execute('''INSERT INTO risk_logs
        (application_id, flags, level, asi_current, asi_previous, missed)
        VALUES (?,?,?,?,?,?)''',
        (app_id, json.dumps(risk['flags']), risk['level'],
         asi_current, asi_previous, missed))
    conn.commit()
    conn.close()
