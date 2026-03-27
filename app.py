from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import json
import time
from datetime import datetime

from config import LND_CONFIG, LOAN_CONFIG, APP_CONFIG
from database import Database
from loans import LoanManager
from payments import PaymentManager

app = Flask(__name__)
app.secret_key = 'lightning-lend-secret-key-change-in-production'

# Initialize modules
db = Database()
loan_manager = LoanManager(db, LOAN_CONFIG)
payment_manager = PaymentManager(LND_CONFIG)

# Helper functions
def get_user_from_session():
    user_id = session.get('user_id')
    if user_id:
        return db.get_user(user_id)
    return None

@app.route('/')
def index():
    user = get_user_from_session()
    pending_loans = db.get_pending_loans()
    summary = loan_manager.get_loan_summary()
    
    return render_template('index.html', 
                         user=user, 
                         pending_loans=pending_loans[:5],
                         summary=summary,
                         config=LOAN_CONFIG)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        user_id = email
        
        user = db.create_user(user_id, name, email)
        session['user_id'] = user_id
        session['user_name'] = name
        
        return redirect(url_for('index'))
    
    return render_template('register.html')

@app.route('/login', methods=['POST'])
def login():
    email = request.form['email']
    user = db.get_user(email)
    
    if user:
        session['user_id'] = email
        session['user_name'] = user['name']
        return redirect(url_for('index'))
    else:
        return "User not found. Please register first.", 404

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/request_loan', methods=['GET', 'POST'])
def request_loan():
    user = get_user_from_session()
    if not user:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        amount = int(request.form['amount'])
        days = int(request.form['days'])
        purpose = request.form['purpose']
        
        loan, message = loan_manager.create_loan_request(
            borrower_id=user['id'],
            borrower_name=user['name'],
            amount=amount,
            days=days,
            purpose=purpose
        )
        
        if loan:
            return redirect(url_for('loan_detail', loan_id=loan['id']))
        else:
            return render_template('request_loan.html', error=message, config=LOAN_CONFIG)
    
    return render_template('request_loan.html', config=LOAN_CONFIG)

@app.route('/loans')
def loans():
    user = get_user_from_session()
    if not user:
        return redirect(url_for('index'))
    
    pending_loans = db.get_pending_loans()
    
    return render_template('loans.html', 
                         pending_loans=pending_loans,
                         config=LOAN_CONFIG)

@app.route('/loan/<int:loan_id>')
def loan_detail(loan_id):
    user = get_user_from_session()
    if not user:
        return redirect(url_for('index'))
    
    loan = db.get_loan(loan_id)
    if not loan:
        return "Loan not found", 404
    
    repayments = db.get_repayments(loan_id)
    total_repaid = db.get_total_repaid(loan_id)
    
    return render_template('loan_detail.html', 
                         loan=loan, 
                         repayments=repayments,
                         total_repaid=total_repaid,
                         user=user)

@app.route('/lend/<int:loan_id>', methods=['GET', 'POST'])
def lend(loan_id):
    user = get_user_from_session()
    if not user:
        return redirect(url_for('index'))
    
    loan = db.get_loan(loan_id)
    if not loan or loan['status'] != 'pending':
        return "Loan not available", 400
    
    if request.method == 'POST':
        # Generate invoice for the loan amount
        invoice = payment_manager.generate_invoice(
            amount_sats=loan['amount_sats'],
            memo=f"Loan #{loan_id} to {loan['borrower_name']}"
        )
        
        if invoice:
            session['pending_loan'] = loan_id
            return render_template('pay_invoice.html', 
                                 invoice=invoice,
                                 amount=loan['amount_sats'],
                                 purpose="funding loan")
    
    return render_template('lend.html', loan=loan)

@app.route('/fund_loan', methods=['POST'])
def fund_loan():
    user = get_user_from_session()
    if not user:
        return redirect(url_for('index'))
    
    r_hash = request.form.get('r_hash')
    loan_id = session.get('pending_loan')
    
    if not loan_id:
        return "No pending loan", 400
    
    # Check if payment was made
    if payment_manager.check_payment(r_hash):
        # Fund the loan
        loan, message = loan_manager.fund_loan(
            loan_id=loan_id,
            lender_id=user['id'],
            lender_name=user['name'],
            funding_tx=r_hash
        )
        
        session.pop('pending_loan', None)
        return redirect(url_for('loan_detail', loan_id=loan_id))
    else:
        return "Payment not confirmed yet. Please try again.", 400

@app.route('/repay/<int:loan_id>', methods=['GET', 'POST'])
def repay(loan_id):
    user = get_user_from_session()
    if not user:
        return redirect(url_for('index'))
    
    loan = db.get_loan(loan_id)
    if not loan or loan['borrower_id'] != user['id']:
        return "Not authorized", 403
    
    if loan['status'] not in ['funded', 'active', 'overdue']:
        return "Loan cannot be repaid", 400
    
    if request.method == 'POST':
        amount = int(request.form['amount'])
        
        # Generate invoice for repayment
        invoice = payment_manager.generate_invoice(
            amount_sats=amount,
            memo=f"Repayment for Loan #{loan_id}"
        )
        
        if invoice:
            session['repay_loan'] = loan_id
            session['repay_amount'] = amount
            return render_template('pay_invoice.html', 
                                 invoice=invoice,
                                 amount=amount,
                                 purpose=f"repaying loan #{loan_id}")
    
    total_payable = loan['total_payable_sats']
    total_repaid = db.get_total_repaid(loan_id)
    remaining = total_payable - total_repaid
    
    return render_template('repay.html', 
                         loan=loan, 
                         remaining=remaining,
                         total_repaid=total_repaid,
                         config=LOAN_CONFIG)

@app.route('/process_repayment', methods=['POST'])
def process_repayment():
    user = get_user_from_session()
    if not user:
        return redirect(url_for('index'))
    
    r_hash = request.form.get('r_hash')
    loan_id = session.get('repay_loan')
    amount = session.get('repay_amount')
    
    if not loan_id:
        return "No repayment pending", 400
    
    # Check if payment was made
    if payment_manager.check_payment(r_hash):
        # Record repayment
        result, message = loan_manager.make_repayment(loan_id, amount, r_hash)
        
        session.pop('repay_loan', None)
        session.pop('repay_amount', None)
        
        return redirect(url_for('loan_detail', loan_id=loan_id))
    else:
        return "Payment not confirmed yet. Please try again.", 400

@app.route('/my_loans')
def my_loans():
    user = get_user_from_session()
    if not user:
        return redirect(url_for('index'))
    
    loans_as_borrower = db.get_loans_by_user(user['id'], 'borrower')
    loans_as_lender = db.get_loans_by_user(user['id'], 'lender')
    
    return render_template('my_loans.html', 
                         borrowed=loans_as_borrower,
                         lent=loans_as_lender,
                         config=LOAN_CONFIG)

@app.route('/dashboard')
def dashboard():
    user = get_user_from_session()
    if not user:
        return redirect(url_for('index'))
    
    loans = db.get_loans_by_user(user['id'], 'borrower')
    active_loans = [l for l in loans if l['status'] in ['funded', 'active']]
    
    return render_template('dashboard.html', 
                         user=user, 
                         active_loans=active_loans,
                         config=LOAN_CONFIG)

@app.route('/api/check_payment/<r_hash>')
def check_payment(r_hash):
    """API endpoint to check payment status"""
    try:
        settled = payment_manager.check_payment(r_hash)
        return jsonify({"settled": settled})
    except Exception as e:
        return jsonify({"settled": False, "error": str(e)})

if __name__ == '__main__':
    print("=" * 60)
    print("  LIGHTNING MICRO-LEND PLATFORM")
    print("=" * 60)
    print(f"Min Loan: {LOAN_CONFIG['min_loan']} sats")
    print(f"Max Loan: {LOAN_CONFIG['max_loan']} sats")
    print(f"Interest Rate: {LOAN_CONFIG['interest_rate']}%")
    print(f"Loan Period: {LOAN_CONFIG['min_days']}-{LOAN_CONFIG['max_days']} days")
    print()
    print(f"Running at: http://{APP_CONFIG['host']}:{APP_CONFIG['port']}")
    print("Press Ctrl+C to stop")
    print()
    
    app.run(debug=APP_CONFIG['debug'],
            host=APP_CONFIG['host'],
            port=APP_CONFIG['port'])