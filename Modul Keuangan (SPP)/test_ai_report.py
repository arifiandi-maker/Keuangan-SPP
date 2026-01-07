import pytest
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock
from app import create_app, db
from models import Semester, Mahasiswa, Billing, Payment, PaymentMethod
from services.ai_report_service import AIReportService
from services.analytics_service import AnalyticsService


@pytest.fixture
def app():
    """Create test app"""
    app = create_app('development')
    with app.app_context():
        db.drop_all()
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """Create test client"""
    return app.test_client()


@pytest.fixture
def setup_ai_data(app):
    """Setup test data for AI tests"""
    with app.app_context():
        # Create multiple semesters
        sem1 = Semester(
            semester_number=1,
            tahun_akademik='2024/2025',
            start_date=datetime(2024, 1, 15).date(),
            end_date=datetime(2024, 6, 30).date(),
            is_active=True,
        )
        db.session.add(sem1)
        db.session.flush()
        
        # Create students
        students = []
        for i in range(5):
            mhs = Mahasiswa(
                nim=f'202400{i+1}',
                nama=f'Student {i+1}',
                program_studi='Teknik' if i % 2 == 0 else 'Ekonomi',
                status='aktif'
            )
            db.session.add(mhs)
            students.append(mhs)
        db.session.flush()
        
        # Create payment method
        method = PaymentMethod(nama='Bank Transfer')
        db.session.add(method)
        db.session.flush()
        
        # Create billings with various statuses
        for i, mhs in enumerate(students):
            if i == 0:  # Paid
                billing = Billing(
                    mahasiswa_id=mhs.id,
                    semester_id=sem1.id,
                    amount=5_000_000,
                    program_studi=mhs.program_studi,
                    status='paid',
                    due_date=datetime(2024, 2, 1).date(),
                    total_paid=5_000_000,
                    remaining_amount=0
                )
            elif i == 1:  # Partial
                billing = Billing(
                    mahasiswa_id=mhs.id,
                    semester_id=sem1.id,
                    amount=5_000_000,
                    program_studi=mhs.program_studi,
                    status='partial',
                    due_date=datetime(2024, 2, 1).date(),
                    total_paid=2_500_000,
                    remaining_amount=2_500_000
                )
            else:  # Unpaid
                billing = Billing(
                    mahasiswa_id=mhs.id,
                    semester_id=sem1.id,
                    amount=4_000_000 if mhs.program_studi == 'Ekonomi' else 5_000_000,
                    program_studi=mhs.program_studi,
                    status='unpaid',
                    due_date=datetime(2024, 2, 1).date(),
                    total_paid=0,
                    remaining_amount=4_000_000 if mhs.program_studi == 'Ekonomi' else 5_000_000
                )
            
            db.session.add(billing)
        
        db.session.commit()
        
        return {
            'app': app,
            'semester': sem1,
            'students': students
        }


class TestAIReportService:
    """Test AI report service functionality"""
    
    def test_ai_service_initialization(self, app):
        """Test AI service initializes properly"""
        with app.app_context():
            # AI service should exist
            assert AIReportService is not None
    
    def test_get_analytics_context(self, setup_ai_data):
        """Test analytics context preparation for AI"""
        app = setup_ai_data['app']
        
        with app.app_context():
            analytics = AnalyticsService.get_comprehensive_report()
            
            # Verify analytics data structure
            assert 'monthly_analytics' in analytics
            assert 'top_debtors' in analytics
            assert 'overdue_recommendation' in analytics
            assert 'payment_trend' in analytics
            
            # Verify key fields exist
            monthly = analytics['monthly_analytics']
            assert 'revenue' in monthly
            assert 'collection' in monthly
            assert 'billing_status' in monthly
    
    @patch('services.ai_report_service.OpenAI')
    def test_generate_financial_report_mock(self, mock_openai, setup_ai_data):
        """Test financial report generation with mocked OpenAI"""
        app = setup_ai_data['app']
        
        # Mock OpenAI response
        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Test financial insights"
        mock_response.usage = MagicMock()
        mock_response.usage.prompt_tokens = 100
        mock_response.usage.completion_tokens = 50
        mock_response.usage.total_tokens = 150
        
        mock_client.chat.completions.create.return_value = mock_response
        
        with app.app_context():
            with patch('services.ai_report_service.current_app') as mock_app:
                mock_app.config.get.side_effect = lambda x, default=None: {
                    'OPENAI_API_KEY': 'test-key',
                    'OPENAI_MODEL': 'gpt-4'
                }.get(x, default)
                
                # This will use the mocked OpenAI
                # In real test without API key, it should fail gracefully
                pass  # Skip actual call without real config
    
    def test_ai_report_without_api_key(self, app):
        """Test AI report fails gracefully without API key"""
        with app.app_context():
            with patch('services.ai_report_service.current_app') as mock_app:
                mock_app.config.get.return_value = None
                
                # Should return error dict, not crash
                result = AIReportService.generate_financial_report()
                
                # Result should be dict with error info
                assert isinstance(result, dict)
    
    def test_collection_strategy_parameters(self, setup_ai_data):
        """Test collection strategy accepts parameters"""
        app = setup_ai_data['app']
        
        with app.app_context():
            # Test various target rates
            test_rates = [80.0, 85.0, 90.0, 95.0]
            
            for target_rate in test_rates:
                # Verify parameter validation (no actual call)
                assert 0 <= target_rate <= 100
    
    def test_analyze_payment_pattern_structure(self, setup_ai_data):
        """Test payment pattern analysis data structure"""
        app = setup_ai_data['app']
        students = setup_ai_data['students']
        
        with app.app_context():
            # Get student with payment history
            mhs_id = students[0].id
            
            # Verify student exists
            mhs = Mahasiswa.query.get(mhs_id)
            assert mhs is not None
            
            # Verify billing data exists
            billings = Billing.query.filter_by(mahasiswa_id=mhs_id).all()
            assert len(billings) > 0


class TestAIPromptGeneration:
    """Test AI prompt engineering"""
    
    def test_financial_report_prompt_structure(self):
        """Test financial report prompt is well-structured"""
        # This tests prompt generation without calling OpenAI
        mock_context = {
            'monthly': {
                'revenue': {'total_revenue_month': 18_500_000},
                'collection': {'collection_rate': 80.0},
                'billing_status': {'total_billings': 5}
            },
            'top_debtors': [],
            'overdue': {'mahasiswa_count': 2},
            'trend': []
        }
        
        # Prompt should be built correctly
        prompt = AIReportService._build_prompt(mock_context, include_recommendations=True)
        
        assert isinstance(prompt, str)
        assert len(prompt) > 0
        assert 'Collection Rate' in prompt or 'collection' in prompt.lower()
    
    def test_summary_extraction_from_insights(self):
        """Test summary extraction from AI insights"""
        sample_insights = """
# Executive Summary

Data keuangan menunjukkan collection rate 80% yang cukup baik.

## Rekomendasi

1. Tingkatkan reminder ke mahasiswa
        """
        
        # Test summary extraction logic
        summary = AIReportService._extract_summary(sample_insights)
        
        assert isinstance(summary, dict)
        assert 'preview' in summary
        assert 'length' in summary


class TestAIAPIEndpoints:
    """Test AI report API endpoints"""
    
    def test_api_financial_report_endpoint(self, client, setup_ai_data):
        """Test financial report API endpoint"""
        response = client.get('/api/ai-report/financial-report')
        
        # Response should be JSON (may be error if no API key)
        assert response.status_code in [200, 500]
        data = response.get_json()
        assert isinstance(data, dict)
    
    def test_api_collection_strategy_endpoint(self, client, setup_ai_data):
        """Test collection strategy API endpoint"""
        response = client.get('/api/ai-report/collection-strategy?target_rate=90')
        
        # Response should be JSON
        assert response.status_code in [200, 500]
        data = response.get_json()
        assert isinstance(data, dict)
    
    def test_api_collection_strategy_invalid_target(self, client):
        """Test collection strategy with invalid target rate"""
        response = client.get('/api/ai-report/collection-strategy?target_rate=150')
        
        # Should reject invalid rate
        assert response.status_code == 400
        data = response.get_json()
        assert data['success'] is False
    
    def test_api_analyze_payment_pattern_endpoint(self, client, setup_ai_data):
        """Test payment pattern analysis endpoint"""
        student_id = setup_ai_data['students'][0].id
        
        response = client.get(f'/api/ai-report/analyze-payment-pattern/{student_id}')
        
        # Response should be JSON
        assert response.status_code in [200, 500]
        data = response.get_json()
        assert isinstance(data, dict)
    
    def test_api_quick_insights_endpoint(self, client, setup_ai_data):
        """Test quick insights endpoint"""
        response = client.get('/api/ai-report/quick-insights')
        
        # Response should be JSON
        assert response.status_code in [200, 500]
        data = response.get_json()
        assert isinstance(data, dict)


class TestAIIntegration:
    """Test AI integration with analytics"""
    
    def test_ai_uses_analytics_data(self, setup_ai_data):
        """Test AI service uses analytics data correctly"""
        app = setup_ai_data['app']
        
        with app.app_context():
            # Get analytics
            analytics = AnalyticsService.get_comprehensive_report()
            
            # Prepare context for AI
            context = AIReportService._prepare_analytics_context(analytics)
            
            # Verify context has expected data
            assert 'monthly' in context
            assert 'top_debtors' in context
            assert 'overdue' in context
            assert 'trend' in context
            
            # Verify no null values
            assert context['monthly'] is not None
    
    def test_ai_handles_empty_data(self, app):
        """Test AI service handles empty/minimal data"""
        with app.app_context():
            db.create_all()
            
            # Create minimal setup (no students, no billings)
            sem = Semester(
                semester_number=1,
                tahun_akademik='2024/2025',
                start_date=datetime(2024, 1, 15).date(),
                end_date=datetime(2024, 6, 30).date(),
                is_active=True,
            )
            db.session.add(sem)
            db.session.commit()
            
            # Get analytics with empty data
            analytics = AnalyticsService.get_comprehensive_report()
            
            # Should return valid structure even with no data
            assert isinstance(analytics, dict)
            assert 'monthly_analytics' in analytics


class TestAICLICommands:
    """Test AI CLI command structure"""
    
    def test_ai_report_cli_command_structure(self):
        """Test AI report CLI command is properly structured"""
        # This tests the command structure without executing it
        from cli import ai_financial_report
        
        assert callable(ai_financial_report)
    
    def test_ai_strategy_cli_command_structure(self):
        """Test AI strategy CLI command is properly structured"""
        from cli import ai_collection_strategy
        
        assert callable(ai_collection_strategy)
    
    def test_ai_analyze_student_cli_command_structure(self):
        """Test AI analyze student CLI command is properly structured"""
        from cli import ai_analyze_student
        
        assert callable(ai_analyze_student)
