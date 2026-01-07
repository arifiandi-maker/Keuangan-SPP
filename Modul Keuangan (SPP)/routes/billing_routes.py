from flask import Blueprint, request, jsonify
from models import db, Billing, Semester, Mahasiswa
from services.billing_service import BillingService
from datetime import datetime

bp = Blueprint('billing', __name__, url_prefix='/api/billing')


@bp.route('/generate/<int:semester_id>', methods=['POST'])
def generate_billing(semester_id):
    """
    Endpoint untuk generate billing untuk semester tertentu.
    
    POST /api/billing/generate/1
    """
    try:
        result = BillingService.generate_billing_for_semester(semester_id)
        return jsonify(result), 200 if result['success'] else 400
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@bp.route('/generate-active', methods=['POST'])
def generate_billing_active():
    """
    Endpoint untuk generate billing untuk semester aktif.
    
    POST /api/billing/generate-active
    """
    try:
        result = BillingService.generate_billing_for_active_semester()
        return jsonify(result), 200 if result['success'] else 400
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@bp.route('/', methods=['GET'])
def get_all_billings():
    """
    Get semua billing dengan optional filter.
    
    GET /api/billing
    GET /api/billing?semester_id=1
    GET /api/billing?status=unpaid
    GET /api/billing?mahasiswa_id=5
    """
    query = Billing.query
    
    # Filter by semester
    semester_id = request.args.get('semester_id', type=int)
    if semester_id:
        query = query.filter_by(semester_id=semester_id)
    
    # Filter by status
    status = request.args.get('status')
    if status:
        query = query.filter_by(status=status)
    
    # Filter by mahasiswa
    mahasiswa_id = request.args.get('mahasiswa_id', type=int)
    if mahasiswa_id:
        query = query.filter_by(mahasiswa_id=mahasiswa_id)
    
    billings = query.all()
    
    return jsonify([{
        'id': b.id,
        'mahasiswa': {
            'id': b.mahasiswa.id,
            'nim': b.mahasiswa.nim,
            'nama': b.mahasiswa.nama,
            'program_studi': b.mahasiswa.program_studi
        },
        'semester': {
            'id': b.semester.id,
            'tahun_akademik': b.semester.tahun_akademik,
            'semester': b.semester.semester_number
        },
        'amount': b.amount,
        'status': b.status,
        'due_date': b.due_date.strftime('%Y-%m-%d'),
        'total_paid': b.total_paid,
        'remaining_amount': b.remaining_amount
    } for b in billings]), 200


@bp.route('/<int:billing_id>', methods=['GET'])
def get_billing_detail(billing_id):
    """
    Get detail billing tertentu.
    
    GET /api/billing/1
    """
    billing = Billing.query.get_or_404(billing_id)
    
    return jsonify({
        'id': billing.id,
        'mahasiswa': {
            'id': billing.mahasiswa.id,
            'nim': billing.mahasiswa.nim,
            'nama': billing.mahasiswa.nama,
            'program_studi': billing.mahasiswa.program_studi
        },
        'semester': {
            'id': billing.semester.id,
            'tahun_akademik': billing.semester.tahun_akademik,
            'semester': billing.semester.semester_number
        },
        'amount': billing.amount,
        'status': billing.status,
        'issue_date': billing.issue_date.strftime('%Y-%m-%d'),
        'due_date': billing.due_date.strftime('%Y-%m-%d'),
        'total_paid': billing.total_paid,
        'remaining_amount': billing.remaining_amount,
        'payments': [{
            'id': p.id,
            'amount': p.amount,
            'payment_date': p.payment_date.strftime('%Y-%m-%d'),
            'payment_method': p.payment_method.nama,
            'status': p.status,
            'reference_number': p.reference_number
        } for p in billing.payments]
    }), 200


@bp.route('/summary', methods=['GET'])
def get_billing_summary():
    """
    Get summary/ringkasan billing.
    
    GET /api/billing/summary
    GET /api/billing/summary?semester_id=1
    """
    semester_id = request.args.get('semester_id', type=int)
    summary = BillingService.get_billing_summary(semester_id)
    
    return jsonify(summary), 200


@bp.route('/overdue', methods=['GET'])
def get_overdue_billings():
    """
    Get daftar billing yang overdue.
    
    GET /api/billing/overdue
    """
    billings = BillingService.get_overdue_billings()
    
    return jsonify([{
        'id': b.id,
        'mahasiswa': {
            'nim': b.mahasiswa.nim,
            'nama': b.mahasiswa.nama
        },
        'amount': b.amount,
        'status': b.status,
        'due_date': b.due_date.strftime('%Y-%m-%d'),
        'remaining_amount': b.remaining_amount,
        'days_overdue': (datetime.now().date() - b.due_date).days
    } for b in billings]), 200

@bp.route('/calculate-penalty/<int:billing_id>', methods=['POST'])
def calculate_penalty(billing_id):
    """
    Hitung denda keterlambatan untuk billing tertentu.
    
    POST /api/billing/calculate-penalty/1
    """
    try:
        result = BillingService.calculate_penalty(billing_id)
        return jsonify(result), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@bp.route('/calculate-all-penalties', methods=['POST'])
def calculate_all_penalties():
    """
    Hitung denda untuk semua billing overdue.
    
    POST /api/billing/calculate-all-penalties
    """
    try:
        result = BillingService.calculate_all_penalties()
        return jsonify(result), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@bp.route('/check-krs/<int:mahasiswa_id>', methods=['GET'])
def check_krs_eligibility(mahasiswa_id):
    """
    Cek apakah mahasiswa boleh registrasi KRS.
    
    GET /api/billing/check-krs/1
    """
    try:
        result = BillingService.can_register_krs(mahasiswa_id)
        return jsonify(result), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500