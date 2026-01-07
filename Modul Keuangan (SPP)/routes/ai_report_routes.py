from flask import Blueprint, request, jsonify
from services.ai_report_service import AIReportService

bp = Blueprint('ai_report', __name__, url_prefix='/api/ai-report')


@bp.route('/financial-report', methods=['GET'])
def generate_financial_report():
    """
    Generate AI-powered financial report.
    
    GET /api/ai-report/financial-report
    GET /api/ai-report/financial-report?month=1&year=2025&include_recommendations=true
    """
    month = request.args.get('month', type=int)
    year = request.args.get('year', type=int)
    include_recommendations = request.args.get('include_recommendations', 'true').lower() == 'true'
    
    result = AIReportService.generate_financial_report(
        month=month,
        year=year,
        include_recommendations=include_recommendations
    )
    
    status_code = 200 if result.get('success') else 500
    return jsonify(result), status_code


@bp.route('/collection-strategy', methods=['GET'])
def generate_collection_strategy():
    """
    Generate AI-powered collection strategy.
    
    GET /api/ai-report/collection-strategy
    GET /api/ai-report/collection-strategy?target_rate=90
    """
    target_rate = request.args.get('target_rate', 90.0, type=float)
    
    if target_rate < 0 or target_rate > 100:
        return jsonify({
            'success': False,
            'message': 'Target rate harus antara 0-100'
        }), 400
    
    result = AIReportService.generate_collection_strategy(target_collection_rate=target_rate)
    
    status_code = 200 if result.get('success') else 500
    return jsonify(result), status_code


@bp.route('/analyze-payment-pattern/<int:mahasiswa_id>', methods=['GET'])
def analyze_payment_pattern(mahasiswa_id):
    """
    Analyze payment pattern mahasiswa tertentu menggunakan AI.
    
    GET /api/ai-report/analyze-payment-pattern/1
    """
    result = AIReportService.analyze_payment_pattern(mahasiswa_id)
    
    status_code = 200 if result.get('success') else 500
    return jsonify(result), status_code


@bp.route('/quick-insights', methods=['GET'])
def get_quick_insights():
    """
    Get quick AI insights tanpa detailed report.
    
    GET /api/ai-report/quick-insights
    """
    result = AIReportService.generate_financial_report(include_recommendations=False)
    
    if result.get('success'):
        # Return only summary
        return jsonify({
            'success': True,
            'generated_at': result['generated_at'],
            'insights': result['report']['ai_insights'],
            'summary': result['report']['summary']
        }), 200
    else:
        return jsonify(result), 500
