import json
import hmac
import hashlib
import os
from typing import Optional, Dict, Any
from datetime import datetime

from flask import current_app
from models import db, Billing, Payment, PaymentMethod, Mahasiswa


class PaymentService:
    """
    Payment workflow service:
    - process_payment(billing_id, amount, method)
    - handle_webhook(payload)
    Ensures atomic DB transactions and consistent billing status updates.
    """

    @staticmethod
    def _resolve_method(method: Any) -> PaymentMethod:
        """
        Resolve payment method by id or name.
        """
        if isinstance(method, int):
            obj = PaymentMethod.query.get(method)
            if not obj:
                raise ValueError("Payment method ID tidak ditemukan")
            return obj
        # Assume string name
        obj = PaymentMethod.query.filter_by(nama=str(method)).first()
        if not obj:
            raise ValueError("Payment method nama tidak ditemukan")
        return obj

    @staticmethod
    def process_payment(
        billing_id: int,
        amount: int,
        method: Any,
        reference_number: Optional[str] = None,
        notes: Optional[str] = None,
        status: str = "confirmed",
    ) -> Dict[str, Any]:
        """
        Process a payment atomically and update related billing.
        Rules:
        - Create payment record
        - Update billing totals and status
        - If amount < billing.amount (remaining after previous payments) → status 'partial'
        - If total_paid_after >= billing.amount → status 'paid'
        """
        if amount is None or amount <= 0:
            raise ValueError("Amount harus > 0")

        billing = Billing.query.get(billing_id)
        if not billing:
            raise ValueError("Billing tidak ditemukan")

        method_obj = PaymentService._resolve_method(method)

        # Atomic transaction (nested to allow use within existing transactions)
        with db.session.begin_nested():
            # Prevent over-payment
            if amount > billing.remaining_amount:
                raise ValueError(
                    f"Jumlah pembayaran melebihi sisa tagihan (Rp{billing.remaining_amount:,.0f})"
                )

            payment = Payment(
                billing_id=billing.id,
                payment_method_id=method_obj.id,
                amount=amount,
                status=status,
                reference_number=reference_number,
                notes=notes,
            )
            db.session.add(payment)

            # Update billing aggregates
            total_paid_after = (billing.total_paid or 0) + amount
            billing.total_paid = total_paid_after
            billing.remaining_amount = max(billing.amount - total_paid_after, 0)

            # Status logic
            if billing.remaining_amount == 0:
                billing.status = "paid"
            elif total_paid_after > 0:
                billing.status = "partial"
            else:
                billing.status = "unpaid"
        
        # Prepare email data
        mahasiswa = billing.mahasiswa
        email_data = {
            'mahasiswa': {
                'nim': mahasiswa.nim,
                'nama': mahasiswa.nama,
                'program_studi': mahasiswa.program_studi,
                'email': f"mahasiswa_{mahasiswa.nim}@university.ac.id"
            },
            'payment': {
                'amount': amount,
                'method': method_obj.nama,
                'payment_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'reference_number': reference_number or f"PAY-{billing.id}-{datetime.now().strftime('%Y%m%d%H%M%S')}"
            },
            'billing': {
                'id': billing.id,
                'amount': billing.amount,
                'status': billing.status,
                'total_paid': billing.total_paid,
                'remaining_amount': billing.remaining_amount
            }
        }
        
        # Send email receipt (async - don't block on failure)
        try:
            from services.email_service import EmailService
            EmailService.send_payment_receipt(
                email_data, 
                email_data['mahasiswa']['email']
            )
        except Exception as e:
            # Log error but don't fail the payment
            print(f"Warning: Failed to send email receipt: {str(e)}")

        return {
            "success": True,
            "message": "Pembayaran diproses",
            "payment": {
                "billing_id": billing.id,
                "amount": amount,
                "status": status,
                "method": method_obj.nama,
                "reference_number": reference_number,
            },
            "billing": {
                "id": billing.id,
                "status": billing.status,
                "total_paid": billing.total_paid,
                "remaining_amount": billing.remaining_amount,
            },
        }

    @staticmethod
    def _verify_signature(raw_body: bytes, signature: str) -> bool:
        """
        Verify HMAC-SHA256 signature using PAYMENT_WEBHOOK_SECRET.
        Signature should be hex digest of HMAC(secret, raw_body).
        """
        # Prefer Flask config, fallback to environment
        secret = (
            (current_app.config.get("PAYMENT_WEBHOOK_SECRET") if current_app else None)
            or os.getenv("PAYMENT_WEBHOOK_SECRET", "dev-secret")
        )
        if not signature:
            return False
        mac = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
        # Use hmac.compare_digest for timing-safe comparison
        return hmac.compare_digest(mac, signature)

    @staticmethod
    def handle_webhook(raw_body: bytes, signature: str) -> Dict[str, Any]:
        """
        Handle payment gateway webhook atomically.
        Steps:
        - Verify signature
        - Extract transaction_id, amount, status, billing_id, method
        - Call process_payment (for success/settlement)
        - Return 200 OK payload
        """
        # Security: verify signature
        if not PaymentService._verify_signature(raw_body, signature):
            return {"success": False, "message": "Invalid signature"}

        try:
            payload = json.loads(raw_body.decode("utf-8"))
        except Exception:
            return {"success": False, "message": "Invalid JSON payload"}

        transaction_id = payload.get("transaction_id")
        amount = payload.get("amount")
        status = payload.get("status")  # e.g., 'success', 'settlement', 'failed'
        billing_id = payload.get("billing_id")
        method = payload.get("method", "Bank Transfer")

        if not all([transaction_id, amount, billing_id, status]):
            return {"success": False, "message": "Missing fields in payload"}

        if status in ("success", "settlement", "paid"):
            result = PaymentService.process_payment(
                billing_id=billing_id,
                amount=int(amount),
                method=method,
                reference_number=str(transaction_id),
                status="confirmed",
            )
            return {"success": True, "message": "Webhook processed", "data": result}
        elif status in ("failed", "cancelled"):
            # Record failed payment atomically for audit trail
            billing = Billing.query.get(billing_id)
            method_obj = PaymentService._resolve_method(method)
            with db.session.begin_nested():
                payment = Payment(
                    billing_id=billing.id,
                    payment_method_id=method_obj.id,
                    amount=int(amount),
                    status="failed",
                    reference_number=str(transaction_id),
                    notes="Webhook: failed/cancelled",
                )
                db.session.add(payment)
                # Do not change billing totals for failed
            return {"success": True, "message": "Webhook processed (failed)"}
        else:
            return {"success": False, "message": f"Unhandled status: {status}"}
