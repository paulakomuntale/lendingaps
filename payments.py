import base64
import io
import qrcode
from lnd_client import LNDClient

class PaymentManager:
    def __init__(self, lnd_config):
        self.lnd = LNDClient(
            lnd_dir=lnd_config['lnd_dir'],
            rest_host=lnd_config['rest_host']
        )
    
    def generate_invoice(self, amount_sats, memo):
        """Generate Lightning invoice for payment"""
        try:
            result = self.lnd.add_invoice(amount=amount_sats, memo=memo)
            payment_request = result["payment_request"]
            r_hash = base64.b64decode(result["r_hash"]).hex()
            
            # Generate QR code
            qr = qrcode.QRCode(version=1, box_size=10, border=4)
            qr.add_data(payment_request.upper())
            qr.make(fit=True)
            img = qr.make_image(fill_color="black", back_color="white")
            
            buffer = io.BytesIO()
            img.save(buffer, format="PNG")
            qr_base64 = base64.b64encode(buffer.getvalue()).decode("utf-8")
            
            return {
                'payment_request': payment_request,
                'r_hash': r_hash,
                'qr_base64': qr_base64
            }
        except Exception as e:
            print(f"Error generating invoice: {e}")
            return None
    
    def check_payment(self, r_hash):
        """Check if invoice has been paid"""
        try:
            invoice = self.lnd.lookup_invoice(r_hash)
            return invoice.get("settled", False)
        except:
            return False