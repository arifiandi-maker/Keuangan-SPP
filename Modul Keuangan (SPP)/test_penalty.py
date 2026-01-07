import pytest
from datetime import datetime, timedelta
from app import create_app, db
from models import Semester, Mahasiswa, Billing, Payment, PaymentMethod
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
def setup_penalty_data(app):
    """Setup test data for penalty tests"""
    with app.app_context():
        # Create semester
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
        db.session.flush()
        
        # Create student
        mhs = Mahasiswa(
            nim='2024001',
            nama='Adi',
            program_studi='Teknik',
            status='aktif'
        )
        db.session.add(mhs)
        db.session.flush()
        
        # Create billing (overdue by 15 days)
        due_date = datetime.now().date() - timedelta(days=15)
        billing = Billing(
            mahasiswa_id=mhs.id,
            semester_id=sem.id,
            amount=5_000_000,
            program_studi='Teknik',
            status='unpaid',
            due_date=due_date,
            remaining_amount=5_000_000,
            penalty_amount=0,
            penalty_rate=50_000
        )
        db.session.add(billing)
        db.session.commit()
        
        return {
            'app': app,
            'semester': sem,
            'mahasiswa': mhs,
            'billing': billing
        }


class TestPenaltyCalculation:
    """Test penalty calculation functionality"""
    
    def test_calculate_penalty_overdue(self, setup_penalty_data):
        """Test penalty calculation for overdue billing"""
        app = setup_penalty_data['app']
        billing = setup_penalty_data['billing']
        
        with app.app_context():
            result = BillingService.calculate_penalty(billing.id)
            
            assert result['success'] is True
            assert result['penalty_amount'] == 750_000  # 50_000 * 15 days
            assert result['days_overdue'] == 15
            assert result['billing']['status'] == 'unpaid'
            
            # Verify penalty updated in DB
            updated_billing = Billing.query.get(billing.id)
            assert updated_billing.penalty_amount == 750_000
    
    def test_calculate_penalty_not_yet_due(self, app):
        """Test penalty when billing not yet due"""
        with app.app_context():
            db.create_all()
            
            # Create future due date
            sem = Semester(
                semester_number=1,
                tahun_akademik='2024/2025',
                start_date=datetime(2024, 1, 15).date(),
                end_date=datetime(2024, 6, 30).date(),
                is_active=True
            )
            db.session.add(sem)
            db.session.flush()
            
            mhs = Mahasiswa(
                nim='2024002',
                nama='Budi',
                program_studi='Teknik',
                status='aktif'
            )
            db.session.add(mhs)
            db.session.flush()
            
            future_date = datetime.now().date() + timedelta(days=10)
            billing = Billing(
                mahasiswa_id=mhs.id,
                semester_id=sem.id,
                amount=5_000_000,
                program_studi='Teknik',
                status='unpaid',
                due_date=future_date,
                remaining_amount=5_000_000
            )
            db.session.add(billing)
            db.session.commit()
            
            result = BillingService.calculate_penalty(billing.id)
            
            assert result['success'] is True
            assert result['penalty_amount'] == 0
            assert result['message'] == 'Billing belum jatuh tempo'
    
    def test_penalty_max_cap(self, app):
        """Test penalty maximum cap (50% of amount)"""
        with app.app_context():
            db.create_all()
            
            sem = Semester(
                semester_number=1,
                tahun_akademik='2024/2025',
                start_date=datetime(2024, 1, 15).date(),
                end_date=datetime(2024, 6, 30).date(),
                is_active=True
            )
            db.session.add(sem)
            db.session.flush()
            
            mhs = Mahasiswa(
                nim='2024003',
                nama='Citra',
                program_studi='Ekonomi',
                status='aktif'
            )
            db.session.add(mhs)
            db.session.flush()
            
            # Overdue 100 days (would be 5 million penalty, but capped at 50%)
            due_date = datetime.now().date() - timedelta(days=100)
            billing = Billing(
                mahasiswa_id=mhs.id,
                semester_id=sem.id,
                amount=4_000_000,
                program_studi='Ekonomi',
                status='unpaid',
                due_date=due_date,
                remaining_amount=4_000_000,
                penalty_rate=50_000
            )
            db.session.add(billing)
            db.session.commit()
            
            result = BillingService.calculate_penalty(billing.id)
            
            # Expected: 50_000 * 100 = 5_000_000, but capped at 50% of 4_000_000 = 2_000_000
            assert result['penalty_amount'] == 2_000_000
            assert result['max_penalty'] == 2_000_000
    
    def test_calculate_all_penalties(self, app):
        """Test batch penalty calculation"""
        with app.app_context():
            db.create_all()
            
            sem = Semester(
                semester_number=1,
                tahun_akademik='2024/2025',
                start_date=datetime(2024, 1, 15).date(),
                end_date=datetime(2024, 6, 30).date(),
                is_active=True
            )
            db.session.add(sem)
            db.session.flush()
            
            # Create 3 students with overdue billings
            for i in range(3):
                mhs = Mahasiswa(
                    nim=f'202400{i+4}',
                    nama=f'Student {i+1}',
                    program_studi='Teknik',
                    status='aktif'
                )
                db.session.add(mhs)
                db.session.flush()
                
                due_date = datetime.now().date() - timedelta(days=20)
                billing = Billing(
                    mahasiswa_id=mhs.id,
                    semester_id=sem.id,
                    amount=5_000_000,
                    program_studi='Teknik',
                    status='unpaid',
                    due_date=due_date,
                    remaining_amount=5_000_000
                )
                db.session.add(billing)
            
            db.session.commit()
            
            result = BillingService.calculate_all_penalties()
            
            assert result['success'] is True
            assert result['processed_count'] == 3
            assert result['total_overdue'] == 3
    
    def test_api_calculate_penalty(self, client, setup_penalty_data):
        """Test penalty calculation via API"""
        billing_id = setup_penalty_data['billing'].id
        
        response = client.post(f'/api/billing/calculate-penalty/{billing_id}')
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['success'] is True
        assert data['penalty_amount'] == 750_000
    
    def test_api_calculate_all_penalties(self, client, setup_penalty_data):
        """Test batch penalty calculation via API"""
        response = client.post('/api/billing/calculate-all-penalties')
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['success'] is True
        assert data['processed_count'] >= 1


class TestPenaltyIntegration:
    """Test penalty integration with other systems"""
    
    def test_penalty_with_partial_payment(self, app):
        """Test penalty calculation with partial payment"""
        with app.app_context():
            db.create_all()
            
            sem = Semester(
                semester_number=1,
                tahun_akademik='2024/2025',
                start_date=datetime(2024, 1, 15).date(),
                end_date=datetime(2024, 6, 30).date(),
                is_active=True
            )
            db.session.add(sem)
            db.session.flush()
            
            mhs = Mahasiswa(
                nim='2024010',
                nama='Dani',
                program_studi='Teknik',
                status='aktif'
            )
            db.session.add(mhs)
            db.session.flush()
            
            method = PaymentMethod(nama='Bank Transfer')
            db.session.add(method)
            db.session.flush()
            
            due_date = datetime.now().date() - timedelta(days=10)
            billing = Billing(
                mahasiswa_id=mhs.id,
                semester_id=sem.id,
                amount=5_000_000,
                program_studi='Teknik',
                status='unpaid',
                due_date=due_date,
                remaining_amount=5_000_000,
                total_paid=0
            )
            db.session.add(billing)
            db.session.flush()
            
            # Add partial payment
            payment = Payment(
                billing_id=billing.id,
                payment_method_id=method.id,
                amount=2_500_000,
                status='confirmed'
            )
            db.session.add(payment)
            db.session.commit()
            
            # Update billing status
            BillingService.update_billing_status(billing.id)
            
            # Calculate penalty
            result = BillingService.calculate_penalty(billing.id)
            
            assert result['success'] is True
            assert result['penalty_amount'] == 500_000  # 50_000 * 10 days
            
            # Verify billing still partial
            updated_billing = Billing.query.get(billing.id)
            assert updated_billing.status == 'partial'
            assert updated_billing.penalty_amount == 500_000
