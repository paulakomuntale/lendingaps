import base64
import json

class LNDClient:
    def __init__(self, lnd_dir=None, rest_host=None):
        self.lnd_dir = lnd_dir
        self.rest_host = rest_host
    
    def add_invoice(self, amount, memo):
        """Create a Lightning invoice (mock for testing)"""
        return {
            'payment_request': f'lnbcrt{amount}n1p{"x"*50}',
            'r_hash': base64.b64encode(b'test_hash').decode()
        }
    
    def lookup_invoice(self, r_hash):
        """Check invoice status (mock for testing)"""
        return {'settled': True}
    
    def get_info(self):
        """Get node info (mock for testing)"""
        return {
            'alias': 'lightning-lend-test',
            'num_active_channels': 1,
            'synced_to_chain': True
        }
    
    def channel_balance(self):
        """Get channel balance (mock for testing)"""
        return {'local_balance': {'sat': 1000000}}