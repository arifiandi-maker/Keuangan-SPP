"""
Unit tests untuk Billing System.
"""

import pytest
from datetime import datetime, timedelta
from app import create_app, db
from models import Mahasiswa, Semester, Billing, PaymentMethod, Payment
from services.billing_service import BillingService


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
def setup_data(app):
    """Setup test data."""
    with app.app_context():
        # Create payment methods
        method1 = PaymentMethod(nama='Bank Transfer')
        method2 = PaymentMethod(nama='E-Wallet')
        db.session.add_all([method1, method2])
        
        # Create semester
        start_date = datetime(2024, 1, 15).date()
        end_date = datetime(2024, 6, 30).date()
        semester = Semester(
            semester_number=1,
            tahun_akademik='2024/2025',
            start_date=start_date,
            end_date=end_date,
            is_active=True
        )
        db.session.add(semester)
        
        # Create mahasiswa
        students = [
            Mahasiswa(nim='2024001', nama='Adi', program_studi='Teknik', status='aktif'),
            Mahasiswa(nim='2024002', nama='Budi', program_studi='Ekonomi', status='aktif'),
            Mahasiswa(nim='2024003', nama='Citra', program_studi='Teknik', status='aktif'),
        ]
        for student in students:
            db.session.add(student)
        
        db.session.commit()
        
        return {
            'semester': semester,
            'students': students,
            'methods': [method1, method2]
        }


class TestBillingService:
    """Test BillingService."""
    
    def test_generate_billing_for_semester(self, app, setup_data):
        """Test generate billing untuk semester."""
        with app.app_context():
            semester = setup_data['semester']
            
            result = BillingService.generate_billing_for_semester(semester.id)
            
            assert result['success'] == True
            assert result['created_count'] == 3
            assert result['skipped_count'] == 0
            
            # Check billing created
            billings = Billing.query.all()
            assert len(billings) == 3
            
            # Check due date (2 minggu setelah semester start)
            expected_due_date = semester.start_date + timedelta(days=14)
            assert billings[0].due_date == expected_due_date
    
    def test_billing_amount_by_program_studi(self, app, setup_data):
        """Test amount billing berdasarkan program studi."""
        with app.app_context():
            semester = setup_data['semester']
            BillingService.generate_billing_for_semester(semester.id)
            
            billings = Billing.query.all()
            
            # Check Teknik: 5 juta
            teknik = [b for b in billings if b.program_studi == 'Teknik']
            assert all(b.amount == 5_000_000 for b in teknik)
            
            # Check Ekonomi: 4 juta
            ekonomi = [b for b in billings if b.program_studi == 'Ekonomi']
            assert all(b.amount == 4_000_000 for b in ekonomi)
    
    def test_billing_initial_status_unpaid(self, app, setup_data):
        """Test status awal billing adalah 'unpaid'."""
        with app.app_context():
            semester = setup_data['semester']
            BillingService.generate_billing_for_semester(semester.id)
            
            billings = Billing.query.all()
            assert all(b.status == 'unpaid' for b in billings)
    
    def test_duplicate_billing_not_created(self, app, setup_data):
        """Test billing duplicate tidak dibuat."""
        with app.app_context():
            semester = setup_data['semester']
            
            # Generate first time
            result1 = BillingService.generate_billing_for_semester(semester.id)
            assert result1['created_count'] == 3
            
            # Generate second time
            result2 = BillingService.generate_billing_for_semester(semester.id)
            assert result2['created_count'] == 0
            assert result2['skipped_count'] == 3
            
            # Total billing should still be 3
            assert Billing.query.count() == 3
    
    def test_get_overdue_billings(self, app, setup_data):
        """Test get overdue billings."""
        with app.app_context():
            semester = setup_data['semester']
            BillingService.generate_billing_for_semester(semester.id)
            
            # Manually set due date to past
            billing = Billing.query.first()
            billing.due_date = datetime.now().date() - timedelta(days=5)
            db.session.commit()
            
            overdue = BillingService.get_overdue_billings()
            assert len(overdue) >= 1
            assert billing.id in [b.id for b in overdue]
    
    def test_update_billing_status(self, app, setup_data):
        """Test update billing status."""
        with app.app_context():
            semester = setup_data['semester']
            BillingService.generate_billing_for_semester(semester.id)
            
            billing = Billing.query.first()
            method = PaymentMethod.query.first()
            
            # Create payment - 2.5 juta (partial)
            payment = Payment(
                billing_id=billing.id,
                payment_method_id=method.id,
                amount=2_500_000,
                status='confirmed'
            )
            db.session.add(payment)
            db.session.commit()
            
            BillingService.update_billing_status(billing.id)
            
            assert billing.status == 'partial'
            assert billing.total_paid == 2_500_000
            assert billing.remaining_amount == billing.amount - 2_500_000
            
            # Full payment
            payment2 = Payment(
                billing_id=billing.id,
                payment_method_id=method.id,
                amount=2_500_000,
                status='confirmed'
            )
            db.session.add(payment2)
            db.session.commit()
            
            BillingService.update_billing_status(billing.id)
            
            assert billing.status == 'paid'
            assert billing.remaining_amount == 0


class TestBillingAPI:
    """Test Billing API endpoints."""
    
    def test_generate_billing_endpoint(self, client, app, setup_data):
        """Test POST /api/billing/generate-active endpoint."""
        with app.app_context():
            response = client.post('/api/billing/generate-active')
            
            assert response.status_code == 200
            data = response.get_json()
            assert data['success'] == True
            assert data['created_count'] == 3
    
    def test_get_all_billings(self, client, app, setup_data):
        """Test GET /api/billing endpoint."""
        with app.app_context():
            # Generate billing first
            BillingService.generate_billing_for_semester(setup_data['semester'].id)
            
            response = client.get('/api/billing/')
            
            assert response.status_code == 200
            billings = response.get_json()
            assert len(billings) == 3
    
    def test_get_billing_summary(self, client, app, setup_data):
        """Test GET /api/billing/summary endpoint."""
        with app.app_context():
            BillingService.generate_billing_for_semester(setup_data['semester'].id)
            
            response = client.get('/api/billing/summary')
            
            assert response.status_code == 200
            summary = response.get_json()
            assert summary['total_billings'] == 3
            assert summary['total_amount'] > 0
            assert summary['percentage_paid'] == 0  # No payment yet


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
