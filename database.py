import json
import os# The code snippet you provided is defining a Python class called `Database` that serves as a
# simple database management system. Here is a breakdown of what the class and its methods
# are doing:

from datetime import datetime
import time

class Database:
    def __init__(self):
        self.data_dir = 'data'
        os.makedirs(self.data_dir, exist_ok=True)
        
        self.loans_file = f'{self.data_dir}/loans.json'
        self.users_file = f'{self.data_dir}/users.json'
        self.repayments_file = f'{self.data_dir}/repayments.json'
        
        self._init_files()
    
    def _init_files(self):
        """Initialize database files if they don't exist"""
        if not os.path.exists(self.loans_file):
            self._save_json(self.loans_file, [])
        if not os.path.exists(self.users_file):
            self._save_json(self.users_file, {})
        if not os.path.exists(self.repayments_file):
            self._save_json(self.repayments_file, [])
    
    def _load_json(self, filepath):
        try:
            with open(filepath, 'r') as f:
                return json.load(f)
        except:
            return [] if 'loans' in filepath else {}
    
    def _save_json(self, filepath, data):
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
    
    # User methods
    def get_user(self, user_id):
        users = self._load_json(self.users_file)
        return users.get(user_id)
    
    def create_user(self, user_id, name, email):
        users = self._load_json(self.users_file)
        if user_id not in users:
            users[user_id] = {
                'id': user_id,
                'name': name,
                'email': email,
                'created_at': int(time.time()),
                'total_borrowed': 0,
                'total_repaid': 0,
                'active_loans': 0,
                'completed_loans': 0,
                'reputation': 100  # Start with perfect reputation
            }
            self._save_json(self.users_file, users)
        return users[user_id]
    
    def update_user(self, user_id, updates):
        users = self._load_json(self.users_file)
        if user_id in users:
            users[user_id].update(updates)
            self._save_json(self.users_file, users)
            return users[user_id]
        return None
    
    # Loan methods
    def create_loan(self, loan_data):
        loans = self._load_json(self.loans_file)
        loan_id = len(loans) + 1
        loan = {
            'id': loan_id,
            'created_at': int(time.time()),
            'status': 'pending',  # pending, funded, active, repaid, defaulted
            **loan_data
        }
        loans.append(loan)
        self._save_json(self.loans_file, loans)
        return loan
    
    def get_loan(self, loan_id):
        loans = self._load_json(self.loans_file)
        for loan in loans:
            if loan['id'] == loan_id:
                return loan
        return None
    
    def update_loan(self, loan_id, updates):
        loans = self._load_json(self.loans_file)
        for loan in loans:
            if loan['id'] == loan_id:
                loan.update(updates)
                self._save_json(self.loans_file, loans)
                return loan
        return None
    
    def get_loans_by_user(self, user_id, role='borrower'):
        loans = self._load_json(self.loans_file)
        if role == 'borrower':
            return [l for l in loans if l.get('borrower_id') == user_id]
        else:
            return [l for l in loans if l.get('lender_id') == user_id]
    
    def get_active_loans(self):
        loans = self._load_json(self.loans_file)
        return [l for l in loans if l.get('status') in ['funded', 'active']]
    
    def get_pending_loans(self):
        loans = self._load_json(self.loans_file)
        return [l for l in loans if l.get('status') == 'pending']
    
    # Repayment methods
    def add_repayment(self, loan_id, amount_sats, transaction_hash):
        repayments = self._load_json(self.repayments_file)
        repayment = {
            'loan_id': loan_id,
            'amount_sats': amount_sats,
            'transaction_hash': transaction_hash,
            'timestamp': int(time.time()),
            'date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        repayments.append(repayment)
        self._save_json(self.repayments_file, repayments)
        return repayment
    
    def get_repayments(self, loan_id):
        repayments = self._load_json(self.repayments_file)
        return [r for r in repayments if r['loan_id'] == loan_id]
    
    def get_total_repaid(self, loan_id):
        repayments = self.get_repayments(loan_id)
        return sum(r['amount_sats'] for r in repayments)