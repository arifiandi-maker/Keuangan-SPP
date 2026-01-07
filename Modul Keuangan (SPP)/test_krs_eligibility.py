import pytest
from datetime import datetime
from app import create_app, db
from models import Semester, Mahasiswa, Billing, PaymentMethod
from services.billing_service import BillingService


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
def setup_krs_data(app):
    """Setup test data for KRS tests"""
    with app.app_context():
        # Create semester
        sem = Semester(
            semester_number=1,
            tahun_akademik='2024/2025',
            start_date=datetime(2024, 1, 15).date(),
            end_date=datetime(2024, 6, 30).date(),
            is_active=True,
        )
        db.session.add(sem)
        db.session.flush()
        
        # Create students
        mhs_paid = Mahasiswa(
            nim='2024001',
            nama='Adi Paid',
            program_studi='Teknik',
            status='aktif'
        )
        db.session.add(mhs_paid)
        db.session.flush()
        
        mhs_unpaid = Mahasiswa(
            nim='2024002',
            nama='Budi Unpaid',
            program_studi='Ekonomi',
            status='aktif'
        )
        db.session.add(mhs_unpaid)
        db.session.flush()
        
        # Paid billing
        billing_paid = Billing(
            mahasiswa_id=mhs_paid.id,
            semester_id=sem.id,
            amount=5_000_000,
            program_studi='Teknik',
            status='paid',
            due_date=datetime(2024, 2, 1).date(),
            total_paid=5_000_000,
            remaining_amount=0
        )
        db.session.add(billing_paid)
        
        # Unpaid billing
        billing_unpaid = Billing(
            mahasiswa_id=mhs_unpaid.id,
            semester_id=sem.id,
            amount=4_000_000,
            program_studi='Ekonomi',
            status='unpaid',
            due_date=datetime(2024, 2, 1).date(),
            total_paid=0,
            remaining_amount=4_000_000
        )
        db.session.add(billing_unpaid)
        
        db.session.commit()
        
        return {
            'app': app,
            'semester': sem,
            'mhs_paid': mhs_paid,
            'mhs_unpaid': mhs_unpaid,
            'billing_paid': billing_paid,
            'billing_unpaid': billing_unpaid
        }


class TestKRSEligibility:
    """Test KRS eligibility checking"""
    
    def test_can_register_krs_no_tunggakan(self, setup_krs_data):
        """Test student without tunggakan can register"""
        app = setup_krs_data['app']
        mhs_id = setup_krs_data['mhs_paid'].id
        
        with app.app_context():
            result = BillingService.can_register_krs(mhs_id)
            
            assert result['can_register'] is True
            assert result['message'] == 'Mahasiswa dapat melakukan registrasi KRS'
            assert result['tunggakan']['count'] == 0
            assert result['tunggakan']['total_amount'] == 0
    
    def test_cannot_register_krs_with_tunggakan(self, setup_krs_data):
        """Test student with tunggakan cannot register"""
        app = setup_krs_data['app']
        mhs_id = setup_krs_data['mhs_unpaid'].id
        
        with app.app_context():
            result = BillingService.can_register_krs(mhs_id)
            
            assert result['can_register'] is False
            assert 'tunggakan pembayaran' in result['message']
            assert result['tunggakan']['count'] == 1
            assert result['tunggakan']['total_amount'] == 4_000_000
    
    def test_cannot_register_krs_with_partial_payment(self, setup_krs_data):
        """Test student with partial payment cannot register"""
        app = setup_krs_data['app']
        
        with app.app_context():
            # Create partial payment billing
            sem = setup_krs_data['semester']
            
            mhs = Mahasiswa(
                nim='2024003',
                nama='Citra Partial',
                program_studi='Teknik',
                status='aktif'
            )
            db.session.add(mhs)
            db.session.flush()
            
            billing = Billing(
                mahasiswa_id=mhs.id,
                semester_id=sem.id,
                amount=5_000_000,
                program_studi='Teknik',
                status='partial',
                due_date=datetime(2024, 2, 1).date(),
                total_paid=2_500_000,
                remaining_amount=2_500_000
            )
            db.session.add(billing)
            db.session.commit()
            
            result = BillingService.can_register_krs(mhs.id)
            
            assert result['can_register'] is False
            assert result['tunggakan']['count'] == 1
            assert result['tunggakan']['total_amount'] == 2_500_000
    
    def test_cannot_register_with_penalty_debt(self, app):
        """Test student with penalty debt cannot register"""
        with app.app_context():
            db.create_all()
            
            sem = Semester(
                semester_number=1,
                tahun_akademik='2024/2025',
                start_date=datetime(2024, 1, 15).date(),
                end_date=datetime(2024, 6, 30).date(),
                is_active=True,
            )
            db.session.add(sem)
            db.session.flush()
            
            mhs = Mahasiswa(
                nim='2024004',
                nama='Dani Penalty',
                program_studi='Teknik',
                status='aktif'
            )
            db.session.add(mhs)
            db.session.flush()
            
            billing = Billing(
                mahasiswa_id=mhs.id,
                semester_id=sem.id,
                amount=5_000_000,
                program_studi='Teknik',
                status='unpaid',
                due_date=datetime(2024, 1, 1).date(),
                total_paid=0,
                remaining_amount=5_000_000,
                penalty_amount=1_000_000  # With penalty
            )
            db.session.add(billing)
            db.session.commit()
            
            result = BillingService.can_register_krs(mhs.id)
            
            assert result['can_register'] is False
            # Total should include penalty
            assert result['tunggakan']['total_amount'] == 6_000_000
    
    def test_api_check_krs_eligible(self, client, setup_krs_data):
        """Test KRS check via API - eligible"""
        mhs_id = setup_krs_data['mhs_paid'].id
        
        response = client.get(f'/api/billing/check-krs/{mhs_id}')
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['can_register'] is True
        assert data['tunggakan']['count'] == 0
    
    def test_api_check_krs_not_eligible(self, client, setup_krs_data):
        """Test KRS check via API - not eligible"""
        mhs_id = setup_krs_data['mhs_unpaid'].id
        
        response = client.get(f'/api/billing/check-krs/{mhs_id}')
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['can_register'] is False
        assert data['tunggakan']['count'] == 1
        assert data['tunggakan']['total_amount'] == 4_000_000
    
    def test_api_check_krs_invalid_student(self, client):
        """Test KRS check with invalid student ID"""
        response = client.get('/api/billing/check-krs/9999')
        
        assert response.status_code == 500
        data = response.get_json()
        assert data['success'] is False
    
    def test_multiple_semesters_unpaid(self, app):
        """Test student with multiple unpaid semesters"""
        with app.app_context():
            db.create_all()
            
            # Create 2 semesters
            sem1 = Semester(
                semester_number=1,
                tahun_akademik='2024/2025',
                start_date=datetime(2024, 1, 15).date(),
                end_date=datetime(2024, 6, 30).date(),
                is_active=False,
            )
            db.session.add(sem1)
            
            sem2 = Semester(
                semester_number=2,
                tahun_akademik='2024/2025',
                start_date=datetime(2024, 8, 1).date(),
                end_date=datetime(2024, 12, 30).date(),
                is_active=True,
            )
            db.session.add(sem2)
            db.session.flush()
            
            mhs = Mahasiswa(
                nim='2024005',
                nama='Eka Multiple',
                program_studi='Teknik',
                status='aktif'
            )
            db.session.add(mhs)
            db.session.flush()
            
            # Unpaid in both semesters
            billing1 = Billing(
                mahasiswa_id=mhs.id,
                semester_id=sem1.id,
                amount=5_000_000,
                program_studi='Teknik',
                status='unpaid',
                due_date=datetime(2024, 2, 1).date(),
                total_paid=0,
                remaining_amount=5_000_000
            )
            db.session.add(billing1)
            
            billing2 = Billing(
                mahasiswa_id=mhs.id,
                semester_id=sem2.id,
                amount=5_000_000,
                program_studi='Teknik',
                status='unpaid',
                due_date=datetime(2024, 8, 15).date(),
                total_paid=0,
                remaining_amount=5_000_000
            )
            db.session.add(billing2)
            db.session.commit()
            
            result = BillingService.can_register_krs(mhs.id)
            
            assert result['can_register'] is False
            assert result['tunggakan']['count'] == 2
            assert result['tunggakan']['total_amount'] == 10_000_000


class TestKRSIntegration:
    """Test KRS eligibility integration scenarios"""
    
    def test_krs_eligibility_after_payment(self, app):
        """Test eligibility changes after payment"""
        with app.app_context():
            db.create_all()
            
            sem = Semester(
                semester_number=1,
                tahun_akademik='2024/2025',
                start_date=datetime(2024, 1, 15).date(),
                end_date=datetime(2024, 6, 30).date(),
                is_active=True,
            )
            db.session.add(sem)
            db.session.flush()
            
            mhs = Mahasiswa(
                nim='2024006',
                nama='Farah Payment',
                program_studi='Ekonomi',
                status='aktif'
            )
            db.session.add(mhs)
            db.session.flush()
            
            billing = Billing(
                mahasiswa_id=mhs.id,
                semester_id=sem.id,
                amount=4_000_000,
                program_studi='Ekonomi',
                status='unpaid',
                due_date=datetime(2024, 2, 1).date(),
                total_paid=0,
                remaining_amount=4_000_000
            )
            db.session.add(billing)
            db.session.commit()
            
            # Before payment - cannot register
            result_before = BillingService.can_register_krs(mhs.id)
            assert result_before['can_register'] is False
            
            # Simulate payment
            billing.total_paid = 4_000_000
            billing.remaining_amount = 0
            billing.status = 'paid'
            db.session.commit()
            
            # After payment - can register
            result_after = BillingService.can_register_krs(mhs.id)
            assert result_after['can_register'] is True
            assert result_after['tunggakan']['count'] == 0
