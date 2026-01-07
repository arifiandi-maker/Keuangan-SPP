from flask import Blueprint, request, jsonify
from models import db, Semester
from datetime import datetime

bp = Blueprint('semester', __name__, url_prefix='/api/semester')


@bp.route('/', methods=['GET'])
def get_all_semesters():
    """
    Get semua semester.
    
    GET /api/semester
    """
    semesters = Semester.query.all()
    
    return jsonify([{
        'id': s.id,
        'semester_number': s.semester_number,
        'tahun_akademik': s.tahun_akademik,
        'start_date': s.start_date.strftime('%Y-%m-%d'),
        'end_date': s.end_date.strftime('%Y-%m-%d'),
        'is_active': s.is_active,
        'created_at': s.created_at.strftime('%Y-%m-%d')
    } for s in semesters]), 200


@bp.route('/', methods=['POST'])
def create_semester():
    """
    Buat semester baru.
    
    POST /api/semester
    {
        "semester_number": 1,
        "tahun_akademik": "2024/2025",
        "start_date": "2024-01-15",
        "end_date": "2024-06-30",
        "is_active": true
    }
    """
    data = request.get_json()
    
    try:
        # Validate required fields
        required_fields = ['semester_number', 'tahun_akademik', 'start_date', 'end_date']
        if not all(field in data for field in required_fields):
            return jsonify({
                'success': False,
                'message': f'Required fields: {", ".join(required_fields)}'
            }), 400
        
        # Parse dates
        start_date = datetime.strptime(data['start_date'], '%Y-%m-%d').date()
        end_date = datetime.strptime(data['end_date'], '%Y-%m-%d').date()
        
        # If is_active=true, set others to false
        if data.get('is_active'):
            Semester.query.update({'is_active': False})
        
        semester = Semester(
            semester_number=data['semester_number'],
            tahun_akademik=data['tahun_akademik'],
            start_date=start_date,
            end_date=end_date,
            is_active=data.get('is_active', False)
        )
        
        db.session.add(semester)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Semester berhasil dibuat',
            'semester': {
                'id': semester.id,
                'semester_number': semester.semester_number,
                'tahun_akademik': semester.tahun_akademik,
                'start_date': semester.start_date.strftime('%Y-%m-%d'),
                'is_active': semester.is_active
            }
        }), 201
        
    except ValueError as e:
        return jsonify({
            'success': False,
            'message': f'Format date salah. Gunakan YYYY-MM-DD'
        }), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@bp.route('/<int:semester_id>', methods=['GET'])
def get_semester_detail(semester_id):
    """
    Get detail semester.
    
    GET /api/semester/1
    """
    semester = Semester.query.get_or_404(semester_id)
    
    return jsonify({
        'id': semester.id,
        'semester_number': semester.semester_number,
        'tahun_akademik': semester.tahun_akademik,
        'start_date': semester.start_date.strftime('%Y-%m-%d'),
        'end_date': semester.end_date.strftime('%Y-%m-%d'),
        'is_active': semester.is_active,
        'billing_count': len(semester.billings)
    }), 200


@bp.route('/<int:semester_id>/activate', methods=['PUT'])
def activate_semester(semester_id):
    """
    Aktifkan semester tertentu (deaktifkan yang lain).
    
    PUT /api/semester/1/activate
    """
    semester = Semester.query.get_or_404(semester_id)
    
    try:
        # Deactivate all other semesters
        Semester.query.update({'is_active': False})
        
        # Activate selected semester
        semester.is_active = True
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'Semester {semester.tahun_akademik} S{semester.semester_number} berhasil diaktifkan'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@bp.route('/<int:semester_id>', methods=['DELETE'])
def delete_semester(semester_id):
    """
    Hapus semester.
    
    DELETE /api/semester/1
    """
    semester = Semester.query.get_or_404(semester_id)
    
    try:
        db.session.delete(semester)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Semester berhasil dihapus'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500
