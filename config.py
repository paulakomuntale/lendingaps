import os

# LND Configuration
LND_CONFIG = {
    'lnd_dir': os.path.expanduser('~/.polar/networks/2/volumes/lnd/bob'),
    'rest_host': 'https://127.0.0.1:8083',
}

# Loan Configuration
LOAN_CONFIG = {
    'min_loan': 5000,      # Minimum loan in sats
    'max_loan': 500000,    # Maximum loan in sats
    'interest_rate': 2,   # 10% interest
    'min_days': 7,         # Minimum loan period
    'max_days': 30,        # Maximum loan period
    'late_fee': 5,         # 5% late fee after due date
}

# App Configuration
APP_CONFIG = {
    'name': 'Lightning Micro-Lend',
    'host': '0.0.0.0',
    'port': 5002,
    'debug': True,
}