from flask import Blueprint, request, jsonify
from models import db, Payment, PaymentMethod, Billing
from services.billing_service import BillingService
from services.payment_service import PaymentService
from datetime import datetime

bp = Blueprint('payment', __name__, url_prefix='/api/payment')


# ===========================
# PAYMENT METHOD ENDPOINTS
# ===========================

@bp.route('/methods', methods=['GET'])
def get_payment_methods():
    """
    Get semua payment methods.
    
    GET /api/payment/methods
    """
    methods = PaymentMethod.query.all()
    
    return jsonify([{
        'id': m.id,
        'nama': m.nama,
        'deskripsi': m.deskripsi,
        'is_active': m.is_active
    } for m in methods]), 200


@bp.route('/methods', methods=['POST'])
def create_payment_method():
    """
    Buat payment method baru.
    
    POST /api/payment/methods
    {
        "nama": "Bank Transfer",
        "deskripsi": "Transfer melalui ATM atau Mobile Banking"
    }
    """
    data = request.get_json()
    
    if not data.get('nama'):
        return jsonify({
            'success': False,
            'message': 'Field "nama" required'
        }), 400
    
    try:
        method = PaymentMethod(
            nama=data['nama'],
            deskripsi=data.get('deskripsi'),
            is_active=data.get('is_active', True)
        )
        
        db.session.add(method)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Payment method berhasil dibuat',
            'method': {
                'id': method.id,
                'nama': method.nama
            }
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


# ===========================
# PAYMENT ENDPOINTS
# ===========================

@bp.route('/', methods=['GET'])
def get_all_payments():
    """
    Get semua pembayaran dengan optional filter.
    
    GET /api/payment
    GET /api/payment?billing_id=1
    GET /api/payment?status=confirmed
    """
    query = Payment.query
    
    billing_id = request.args.get('billing_id', type=int)
    if billing_id:
        query = query.filter_by(billing_id=billing_id)
    
    status = request.args.get('status')
    if status:
        query = query.filter_by(status=status)
    
    payments = query.all()
    
    return jsonify([{
        'id': p.id,
        'billing_id': p.billing_id,
        'amount': p.amount,
        'payment_date': p.payment_date.strftime('%Y-%m-%d'),
        'payment_method': p.payment_method.nama,
        'status': p.status,
        'reference_number': p.reference_number
    } for p in payments]), 200


@bp.route('/', methods=['POST'])
def create_payment():
    """
    Buat pembayaran baru.
    
    POST /api/payment
    {
        "billing_id": 1,
        "payment_method_id": 1,
        "amount": 5000000,
        "reference_number": "BCA-123456789",
        "notes": "Pembayaran cicilan"
    }
    """
    data = request.get_json()
    
    try:
        # Validate required fields
        required_fields = ['billing_id', 'payment_method_id', 'amount']
        if not all(field in data for field in required_fields):
            return jsonify({
                'success': False,
                'message': f'Required fields: {", ".join(required_fields)}'
            }), 400

        # Delegate to service for atomic processing
        result = PaymentService.process_payment(
            billing_id=int(data['billing_id']),
            amount=int(data['amount']),
            method=int(data['payment_method_id']),
            reference_number=data.get('reference_number'),
            notes=data.get('notes'),
            status='confirmed'
        )

        return jsonify({
            'success': True,
            'message': 'Pembayaran berhasil dicatat',
            'data': result
        }), 201

    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 400


@bp.route('/<int:payment_id>', methods=['GET'])
def get_payment_detail(payment_id):
    """
    Get detail pembayaran.
    
    GET /api/payment/1
    """
    payment = Payment.query.get_or_404(payment_id)
    
    return jsonify({
        'id': payment.id,
        'billing_id': payment.billing_id,
        'amount': payment.amount,
        'payment_date': payment.payment_date.strftime('%Y-%m-%d %H:%M:%S'),
        'payment_method': {
            'id': payment.payment_method.id,
            'nama': payment.payment_method.nama
        },
        'status': payment.status,
        'reference_number': payment.reference_number,
        'notes': payment.notes
    }), 200


@bp.route('/<int:payment_id>/cancel', methods=['PUT'])
def cancel_payment(payment_id):
    """
    Cancel pembayaran dan update billing status.
    
    PUT /api/payment/1/cancel
    """
    payment = Payment.query.get_or_404(payment_id)
    
    try:
        payment.status = 'failed'
        db.session.flush()
        
        # Update billing status
        BillingService.update_billing_status(payment.billing_id)
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Pembayaran berhasil dibatalkan'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@bp.route('/webhook', methods=['POST'])
def webhook_handler():
    """
    Payment gateway webhook endpoint.
    Security: verify HMAC signature using PAYMENT_WEBHOOK_SECRET.
    """
    raw_body = request.data or b""
    signature = request.headers.get('X-Signature') or request.args.get('signature')

    result = PaymentService.handle_webhook(raw_body, signature or '')
    status_code = 200 if result.get('success') else 400
    return jsonify(result), status_code


@bp.route('/billing/<int:billing_id>/history', methods=['GET'])
def get_payment_history(billing_id):
    """
    Get history pembayaran untuk billing tertentu.
    
    GET /api/payment/billing/1/history
    """
    billing = Billing.query.get_or_404(billing_id)
    
    return jsonify({
        'billing': {
            'id': billing.id,
            'mahasiswa': {
                'nim': billing.mahasiswa.nim,
                'nama': billing.mahasiswa.nama
            },
            'amount': billing.amount,
            'status': billing.status,
            'total_paid': billing.total_paid,
            'remaining_amount': billing.remaining_amount
        },
        'payments': [{
            'id': p.id,
            'amount': p.amount,
            'payment_date': p.payment_date.strftime('%Y-%m-%d %H:%M:%S'),
            'payment_method': p.payment_method.nama,
            'status': p.status,
            'reference_number': p.reference_number
        } for p in billing.payments]
    }), 200
