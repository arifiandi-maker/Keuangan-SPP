import json
import hmac
import hashlib
from datetime import datetime

import pytest

from app import create_app, db
from models import Semester, Mahasiswa, PaymentMethod, Billing
from services.payment_service import PaymentService


@pytest.fixture
def app():
    app = create_app('development')
    with app.app_context():
        db.drop_all()
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def setup_data(app):
    with app.app_context():
        # Semester active
        start_date = datetime(2024, 1, 15).date()
        end_date = datetime(2024, 6, 30).date()
        sem = Semester(
            semester_number=1,
            tahun_akademik='2024/2025',
            start_date=start_date,
            end_date=end_date,
            is_active=True,
        )
        db.session.add(sem)

        # Students
        mhs = Mahasiswa(nim='2024001', nama='Adi', program_studi='Teknik', status='aktif')
        db.session.add(mhs)

        # Method
        method = PaymentMethod(nama='Bank Transfer')
        db.session.add(method)
        db.session.commit()

        # Generate one billing manually
        due_date = start_date.replace()  # same date, logic tested elsewhere
        bill = Billing(
            mahasiswa_id=mhs.id,
            semester_id=sem.id,
            amount=5_000_000,
            program_studi='Teknik',
            status='unpaid',
            due_date=start_date,
            total_paid=0,
            remaining_amount=5_000_000,
        )
        db.session.add(bill)
        db.session.commit()

        return {
            'semester': sem,
            'student': mhs,
            'method': method,
            'billing': bill,
        }


class TestPaymentService:
    def test_process_payment_partial(self, app, setup_data):
        with app.app_context():
            bill = setup_data['billing']
            method = setup_data['method']

            result = PaymentService.process_payment(
                billing_id=bill.id,
                amount=2_000_000,
                method=method.id,
                reference_number='TEST-001'
            )

            assert result['success']
            assert result['billing']['status'] == 'partial'
            assert result['billing']['total_paid'] == 2_000_000
            assert result['billing']['remaining_amount'] == 3_000_000

    def test_process_payment_paid(self, app, setup_data):
        with app.app_context():
            bill = setup_data['billing']
            method = setup_data['method']

            # Pay full
            result = PaymentService.process_payment(
                billing_id=bill.id,
                amount=5_000_000,
                method=method.id,
                reference_number='TEST-002'
            )

            assert result['success']
            assert result['billing']['status'] == 'paid'
            assert result['billing']['total_paid'] == 5_000_000
            assert result['billing']['remaining_amount'] == 0

    def test_process_payment_overpay_rejected(self, app, setup_data):
        with app.app_context():
            bill = setup_data['billing']
            method = setup_data['method']

            with pytest.raises(ValueError):
                PaymentService.process_payment(
                    billing_id=bill.id,
                    amount=6_000_000,
                    method=method.id,
                    reference_number='TEST-003'
                )


class TestWebhook:
    def _sign(self, app, body: str) -> str:
        secret = app.config.get('PAYMENT_WEBHOOK_SECRET', 'dev-secret')
        mac = hmac.new(secret.encode('utf-8'), body.encode('utf-8'), hashlib.sha256).hexdigest()
        return mac

    def test_webhook_success(self, app, client, setup_data):
        bill = setup_data['billing']
        body = json.dumps({
            'transaction_id': 'TX-001',
            'billing_id': bill.id,
            'amount': 5000000,
            'status': 'success',
            'method': 'Bank Transfer'
        })
        sig = self._sign(app, body)

        resp = client.post('/api/payment/webhook', data=body, headers={'X-Signature': sig}, content_type='application/json')
        assert resp.status_code == 200
        data = resp.get_json()
        assert data['success']

    def test_webhook_invalid_signature(self, app, client, setup_data):
        bill = setup_data['billing']
        body = json.dumps({
            'transaction_id': 'TX-002',
            'billing_id': bill.id,
            'amount': 1000000,
            'status': 'success',
            'method': 'Bank Transfer'
        })
        # Wrong signature
        resp = client.post('/api/payment/webhook', data=body, headers={'X-Signature': 'bad'}, content_type='application/json')
        assert resp.status_code == 400
        data = resp.get_json()
        assert data['success'] is False

    def test_webhook_failed_payment(self, app, client, setup_data):
        bill = setup_data['billing']
        body = json.dumps({
            'transaction_id': 'TX-003',
            'billing_id': bill.id,
            'amount': 2000000,
            'status': 'failed',
            'method': 'Bank Transfer'
        })
        sig = self._sign(app, body)
        resp = client.post('/api/payment/webhook', data=body, headers={'X-Signature': sig}, content_type='application/json')
        assert resp.status_code == 200
        data = resp.get_json()
        assert data['success']
