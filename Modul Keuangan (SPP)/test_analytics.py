"""
Tests untuk Analytics Service
"""
import pytest
import json
import os
import csv
from datetime import datetime, timedelta
from app import create_app
from models import db, Mahasiswa, Semester, Billing, Payment, PaymentMethod
from services.analytics_service import AnalyticsService


@pytest.fixture
def app():
    """Create application for testing."""
    app = create_app('development')
    
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """Create test client."""
    return app.test_client()


@pytest.fixture
def setup_analytics_data(app):
    """Setup test data untuk analytics."""
    with app.app_context():
        # Create payment methods
        methods = [
            PaymentMethod(nama='Bank Transfer'),
            PaymentMethod(nama='E-Wallet'),
        ]
        for method in methods:
            db.session.add(method)
        db.session.commit()

        # Create semester
        today = datetime.now().date()
        semester = Semester(
            semester_number=1,
            tahun_akademik='2024/2025',
            start_date=today - timedelta(days=30),
            end_date=today + timedelta(days=60),
            is_active=True
        )
        db.session.add(semester)
        db.session.commit()

        # Create students
        students = [
            Mahasiswa(nim='2024001', nama='Adi', program_studi='Teknik', status='aktif'),
            Mahasiswa(nim='2024002', nama='Budi', program_studi='Ekonomi', status='aktif'),
            Mahasiswa(nim='2024003', nama='Citra', program_studi='Teknik', status='aktif'),
            Mahasiswa(nim='2024004', nama='Desi', program_studi='Ekonomi', status='aktif'),
            Mahasiswa(nim='2024005', nama='Eka', program_studi='Teknik', status='aktif'),
        ]
        for student in students:
            db.session.add(student)
        db.session.commit()

        # Create billings
        billings = []
        for student in students:
            amount = 5_000_000 if student.program_studi == 'Teknik' else 4_000_000
            billing = Billing(
                mahasiswa_id=student.id,
                semester_id=semester.id,
                amount=amount,
                program_studi=student.program_studi,
                status='unpaid',
                due_date=today + timedelta(days=14),
                total_paid=0,
                remaining_amount=amount
            )
            billings.append(billing)
            db.session.add(billing)
        db.session.commit()

        # Create payments
        method_bank = PaymentMethod.query.filter_by(nama='Bank Transfer').first()
        
        # Adi: partial payment
        payment1 = Payment(
            billing_id=billings[0].id,
            payment_method_id=method_bank.id,
            amount=2_500_000,
            status='confirmed',
            payment_date=datetime.now()
        )
        db.session.add(payment1)

        # Budi: full payment
        payment2 = Payment(
            billing_id=billings[1].id,
            payment_method_id=method_bank.id,
            amount=4_000_000,
            status='confirmed',
            payment_date=datetime.now()
        )
        db.session.add(payment2)

        # Citra: no payment

        # Desi: full payment
        payment3 = Payment(
            billing_id=billings[3].id,
            payment_method_id=method_bank.id,
            amount=4_000_000,
            status='confirmed',
            payment_date=datetime.now()
        )
        db.session.add(payment3)

        db.session.commit()

        # Update billing status
        billings[0].total_paid = 2_500_000
        billings[0].remaining_amount = 2_500_000
        billings[0].status = 'partial'
        
        billings[1].total_paid = 4_000_000
        billings[1].remaining_amount = 0
        billings[1].status = 'paid'
        
        billings[3].total_paid = 4_000_000
        billings[3].remaining_amount = 0
        billings[3].status = 'paid'

        db.session.commit()

        return {
            'methods': methods,
            'semester': semester,
            'students': students,
            'billings': billings
        }


class TestAnalyticsService:
    """Test Analytics Service methods."""

    def test_get_monthly_analytics(self, app, setup_analytics_data):
        """Test monthly analytics generation."""
        with app.app_context():
            analytics = AnalyticsService.get_monthly_analytics(
                datetime.now().month,
                datetime.now().year
            )

            assert 'period' in analytics
            assert 'revenue' in analytics
            assert 'collection' in analytics
            assert 'billing_status' in analytics

            # Check revenue section
            assert 'total_revenue_month' in analytics['revenue']
            assert 'total_outstanding' in analytics['revenue']

            # Check collection section
            assert 'collection_rate' in analytics['collection']
            assert analytics['collection']['collection_rate'] > 0

    def test_get_top_debtors(self, app, setup_analytics_data):
        """Test top debtors extraction."""
        with app.app_context():
            debtors = AnalyticsService.get_top_debtors(limit=10)

            assert len(debtors) > 0
            assert len(debtors) <= 10
            
            # Check structure
            for debtor in debtors:
                assert 'ranking' in debtor
                assert 'nim' in debtor
                assert 'nama' in debtor
                assert 'tunggakan' in debtor
                assert 'status' in debtor

            # Check ranking order
            assert debtors[0]['ranking'] == 1
            assert debtors[-1]['ranking'] == len(debtors)

    def test_get_overdue_debtors_by_period(self, app, setup_analytics_data):
        """Test overdue debtors detection."""
        with app.app_context():
            # Set some billings to overdue
            billings = Billing.query.all()
            for billing in billings:
                if billing.status in ['unpaid', 'partial']:
                    billing.due_date = datetime.now().date() - timedelta(days=70)
            db.session.commit()

            recommendation = AnalyticsService.get_overdue_debtors_by_period(months=2)

            assert 'recommendation' in recommendation
            assert 'mahasiswa_count' in recommendation
            assert 'mahasiswa_list' in recommendation
            assert 'total_overdue_amount' in recommendation

    def test_get_payment_trend(self, app, setup_analytics_data):
        """Test payment trend calculation."""
        with app.app_context():
            trend = AnalyticsService.get_payment_trend(months=6)

            assert 'trend_months' in trend
            assert 'data' in trend
            assert len(trend['data']) == 6

            # Check structure
            for data_point in trend['data']:
                assert 'period' in data_point
                assert 'revenue' in data_point
                assert 'payment_count' in data_point

    def test_get_comprehensive_report(self, app, setup_analytics_data):
        """Test comprehensive report generation."""
        with app.app_context():
            report = AnalyticsService.get_comprehensive_report()

            # Check all sections
            assert 'generated_at' in report
            assert 'monthly_analytics' in report
            assert 'top_debtors' in report
            assert 'overdue_recommendation' in report
            assert 'payment_trend' in report
            assert 'summary' in report

            # Verify JSON serializable
            json_str = json.dumps(report, default=str)
            assert len(json_str) > 0


class TestAnalyticsCSVImport:
    """Test CSV import functionality."""

    def test_import_csv_success(self, app, setup_analytics_data):
        """Test successful CSV import."""
        with app.app_context():
            # Create test CSV
            csv_file = 'test_payments.csv'
            with open(csv_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=['nim', 'jumlah', 'tanggal', 'status'])
                writer.writeheader()
                writer.writerow({
                    'nim': '2024001',
                    'jumlah': '1000000',
                    'tanggal': '2025-01-15',
                    'status': 'confirmed'
                })

            result = AnalyticsService.import_payment_data_from_csv(csv_file)

            assert result['success'] == True
            assert result['created_count'] > 0

            # Clean up
            if os.path.exists(csv_file):
                os.remove(csv_file)

    def test_import_csv_invalid_date(self, app, setup_analytics_data):
        """Test CSV import with invalid date."""
        with app.app_context():
            csv_file = 'test_payments_invalid.csv'
            with open(csv_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=['nim', 'jumlah', 'tanggal', 'status'])
                writer.writeheader()
                writer.writerow({
                    'nim': '2024001',
                    'jumlah': '1000000',
                    'tanggal': 'invalid-date',
                    'status': 'confirmed'
                })

            result = AnalyticsService.import_payment_data_from_csv(csv_file)

            assert result['created_count'] == 0
            assert len(result.get('errors', [])) > 0

            # Clean up
            if os.path.exists(csv_file):
                os.remove(csv_file)

    def test_import_csv_missing_nim(self, app, setup_analytics_data):
        """Test CSV import with non-existent NIM."""
        with app.app_context():
            csv_file = 'test_payments_invalid_nim.csv'
            with open(csv_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=['nim', 'jumlah', 'tanggal', 'status'])
                writer.writeheader()
                writer.writerow({
                    'nim': '9999999',
                    'jumlah': '1000000',
                    'tanggal': '2025-01-15',
                    'status': 'confirmed'
                })

            result = AnalyticsService.import_payment_data_from_csv(csv_file)

            assert result['created_count'] == 0

            # Clean up
            if os.path.exists(csv_file):
                os.remove(csv_file)


class TestAnalyticsAPI:
    """Test Analytics API endpoints."""

    def test_api_monthly_analytics(self, client, app, setup_analytics_data):
        """Test GET /api/analytics/monthly endpoint."""
        with app.app_context():
            response = client.get('/api/analytics/monthly')

            assert response.status_code == 200
            data = response.get_json()
            assert 'period' in data

    def test_api_top_debtors(self, client, app, setup_analytics_data):
        """Test GET /api/analytics/top-debtors endpoint."""
        with app.app_context():
            response = client.get('/api/analytics/top-debtors?limit=5')

            assert response.status_code == 200
            data = response.get_json()
            assert 'debtors' in data
            assert len(data['debtors']) <= 5

    def test_api_overdue_recommendation(self, client, app, setup_analytics_data):
        """Test GET /api/analytics/overdue-recommendation endpoint."""
        with app.app_context():
            response = client.get('/api/analytics/overdue-recommendation?months=2')

            assert response.status_code == 200
            data = response.get_json()
            assert 'data' in data

    def test_api_payment_trend(self, client, app, setup_analytics_data):
        """Test GET /api/analytics/payment-trend endpoint."""
        with app.app_context():
            response = client.get('/api/analytics/payment-trend?months=6')

            assert response.status_code == 200
            data = response.get_json()
            assert 'data' in data

    def test_api_comprehensive_report(self, client, app, setup_analytics_data):
        """Test GET /api/analytics/comprehensive endpoint."""
        with app.app_context():
            response = client.get('/api/analytics/comprehensive')

            assert response.status_code == 200
            data = response.get_json()
            assert data['success'] == True
            assert 'data' in data

    def test_api_csv_template(self, client):
        """Test GET /api/analytics/csv-template endpoint."""
        response = client.get('/api/analytics/csv-template')

        assert response.status_code == 200
        assert b'nim,jumlah,tanggal,status' in response.data


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
