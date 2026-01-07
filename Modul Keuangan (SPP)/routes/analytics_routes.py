"""
Analytics Routes - API endpoints untuk payment analytics dan insights
"""
from flask import Blueprint, request, jsonify, send_file
from services.analytics_service import AnalyticsService
import os
import json

bp = Blueprint('analytics', __name__, url_prefix='/api/analytics')


@bp.route('/import-csv', methods=['POST'])
def import_payment_csv():
    """
    Import payment data dari CSV file.
    
    POST /api/analytics/import-csv
    Content-Type: multipart/form-data
    Files: file (CSV dengan columns: nim, jumlah, tanggal, status)
    """
    if 'file' not in request.files:
        return jsonify({
            'success': False,
            'message': 'No file provided'
        }), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({
            'success': False,
            'message': 'Empty filename'
        }), 400

    if not file.filename.endswith('.csv'):
        return jsonify({
            'success': False,
            'message': 'File harus berformat CSV'
        }), 400

    try:
        # Save file temporarily
        temp_path = os.path.join('/tmp', file.filename)
        file.save(temp_path)

        # Import data
        result = AnalyticsService.import_payment_data_from_csv(temp_path)

        # Clean up
        if os.path.exists(temp_path):
            os.remove(temp_path)

        return jsonify(result), 200 if result['success'] else 400

    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500


@bp.route('/monthly', methods=['GET'])
def get_monthly_analytics():
    """
    Get analytics untuk bulan tertentu.
    
    GET /api/analytics/monthly
    GET /api/analytics/monthly?month=1&year=2025
    """
    month = request.args.get('month', type=int)
    year = request.args.get('year', type=int)

    analytics = AnalyticsService.get_monthly_analytics(month, year)
    return jsonify(analytics), 200


@bp.route('/top-debtors', methods=['GET'])
def get_top_debtors():
    """
    Get top N mahasiswa dengan tunggakan terbesar.
    
    GET /api/analytics/top-debtors
    GET /api/analytics/top-debtors?limit=15
    """
    limit = request.args.get('limit', default=10, type=int)
    
    if limit > 50:
        limit = 50

    debtors = AnalyticsService.get_top_debtors(limit)
    return jsonify({
        'success': True,
        'total_debtors': len(debtors),
        'limit': limit,
        'debtors': debtors
    }), 200


@bp.route('/overdue-recommendation', methods=['GET'])
def get_overdue_recommendation():
    """
    Get rekomendasi mahasiswa dengan tunggakan > N bulan.
    
    GET /api/analytics/overdue-recommendation
    GET /api/analytics/overdue-recommendation?months=3
    """
    months = request.args.get('months', default=2, type=int)

    if months < 1 or months > 12:
        return jsonify({
            'success': False,
            'message': 'months harus antara 1-12'
        }), 400

    recommendation = AnalyticsService.get_overdue_debtors_by_period(months)
    return jsonify({
        'success': True,
        'data': recommendation
    }), 200


@bp.route('/payment-trend', methods=['GET'])
def get_payment_trend():
    """
    Get trend pembayaran untuk N bulan terakhir.
    
    GET /api/analytics/payment-trend
    GET /api/analytics/payment-trend?months=12
    """
    months = request.args.get('months', default=6, type=int)

    if months < 1 or months > 24:
        return jsonify({
            'success': False,
            'message': 'months harus antara 1-24'
        }), 400

    trend = AnalyticsService.get_payment_trend(months)
    return jsonify({
        'success': True,
        'data': trend
    }), 200


@bp.route('/comprehensive', methods=['GET'])
def get_comprehensive_report():
    """
    Get comprehensive analytics report (all sections combined).
    Perfect untuk dashboard frontend.
    
    GET /api/analytics/comprehensive
    """
    try:
        report = AnalyticsService.get_comprehensive_report()
        return jsonify({
            'success': True,
            'data': report
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error generating report: {str(e)}'
        }), 500


@bp.route('/export-json', methods=['POST'])
def export_json():
    """
    Export comprehensive report ke JSON file.
    
    POST /api/analytics/export-json
    """
    try:
        file_path = request.json.get('file_path', 'analytics_report.json') if request.json else 'analytics_report.json'
        
        result = AnalyticsService.export_report_to_json(file_path)
        return jsonify(result), 200 if result['success'] else 400

    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500


@bp.route('/export-csv', methods=['GET'])
def export_csv():
    """
    Export top debtors ke CSV file.
    
    GET /api/analytics/export-csv
    """
    try:
        import csv
        from io import StringIO
        
        debtors = AnalyticsService.get_top_debtors(limit=100)
        
        # Create CSV in memory
        output = StringIO()
        writer = csv.DictWriter(output, fieldnames=[
            'ranking', 'nim', 'nama', 'program_studi', 'tunggakan',
            'total_billing', 'sudah_bayar', 'due_date', 'days_overdue', 'status'
        ])
        writer.writeheader()
        writer.writerows(debtors)
        
        # Return as file
        output.seek(0)
        return output.getvalue(), 200, {
            'Content-Disposition': 'attachment; filename=debtors_report.csv',
            'Content-Type': 'text/csv'
        }

    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500


# Example CSV template
@bp.route('/csv-template', methods=['GET'])
def get_csv_template():
    """
    Download CSV template untuk import data.
    
    GET /api/analytics/csv-template
    """
    template = """nim,jumlah,tanggal,status
2024001,2500000,2025-01-15,confirmed
2024002,5000000,2025-01-16,confirmed
2024003,1000000,2025-01-17,confirmed
2024004,3000000,2025-01-18,confirmed
"""
    return template, 200, {
        'Content-Disposition': 'attachment; filename=payment_template.csv',
        'Content-Type': 'text/csv'
    }
