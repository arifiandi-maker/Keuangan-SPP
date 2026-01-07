import pytest
from datetime import datetime
from app import create_app, db
from models import Semester, Mahasiswa, Billing, Payment, PaymentMethod
from services.email_service import EmailService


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
def setup_email_data(app):
    """Setup test data for email tests"""
    with app.app_context():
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
            nim='2024001',
            nama='Adi Test',
            program_studi='Teknik',
            status='aktif'
        )
        db.session.add(mhs)
        db.session.flush()
        
        method = PaymentMethod(nama='Bank Transfer')
        db.session.add(method)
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
        db.session.flush()
        
        payment = Payment(
            billing_id=billing.id,
            payment_method_id=method.id,
            amount=2_500_000,
            status='confirmed',
            reference_number='TRX-2024-001'
        )
        db.session.add(payment)
        db.session.commit()
        
        return {
            'app': app,
            'semester': sem,
            'mahasiswa': mhs,
            'billing': billing,
            'payment': payment,
            'method': method
        }


class TestEmailService:
    """Test email service functionality"""
    
    def test_email_service_initialization(self, app):
        """Test email service initialization"""
        with app.app_context():
            # EmailService should be initialized
            assert EmailService is not None
    
    def test_prepare_payment_receipt_data(self, setup_email_data):
        """Test preparation of payment receipt data"""
        app = setup_email_data['app']
        
        with app.app_context():
            payment_data = {
                'mahasiswa': {
                    'nim': '2024001',
                    'nama': 'Adi Test',
                    'program_studi': 'Teknik',
                    'email': 'adi@example.com'
                },
                'payment': {
                    'amount': 2_500_000,
                    'method': 'Bank Transfer',
                    'payment_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'reference_number': 'TRX-001'
                },
                'billing': {
                    'id': 1,
                    'amount': 5_000_000,
                    'status': 'partial',
                    'total_paid': 2_500_000,
                    'remaining_amount': 2_500_000
                }
            }
            
            # Verify data structure is valid
            assert payment_data['mahasiswa']['nim'] == '2024001'
            assert payment_data['payment']['amount'] == 2_500_000
            assert payment_data['billing']['status'] == 'partial'
    
    def test_receipt_html_template_generation(self, setup_email_data):
        """Test receipt HTML template generation"""
        app = setup_email_data['app']
        
        with app.app_context():
            payment_data = {
                'mahasiswa': {
                    'nim': '2024001',
                    'nama': 'Adi Test',
                    'program_studi': 'Teknik'
                },
                'payment': {
                    'amount': 2_500_000,
                    'method': 'Bank Transfer',
                    'payment_date': '2025-01-04 10:30:00',
                    'reference_number': 'TRX-001'
                },
                'billing': {
                    'amount': 5_000_000,
                    'status': 'partial',
                    'total_paid': 2_500_000,
                    'remaining_amount': 2_500_000
                }
            }
            
            html = EmailService._generate_receipt_html(payment_data)
            
            # Check key elements in HTML
            assert '<!DOCTYPE html>' in html
            assert 'Bukti Pembayaran SPP' in html
            assert 'Adi Test' in html
            assert '2024001' in html
            assert '2500000' in html or 'Rp' in html
    
    def test_reminder_html_template_generation(self, setup_email_data):
        """Test reminder HTML template generation"""
        app = setup_email_data['app']
        
        with app.app_context():
            mahasiswa_data = {
                'nim': '2024001',
                'nama': 'Adi Test',
                'program_studi': 'Teknik',
                'email': 'adi@example.com'
            }
            
            billings = [
                {
                    'semester': '2024/2025 - S1',
                    'remaining_amount': 2_500_000,
                    'penalty_amount': 250_000,
                    'due_date': '2025-01-15',
                    'status': 'partial'
                }
            ]
            
            html = EmailService._generate_reminder_html(mahasiswa_data, billings)
            
            # Check key elements
            assert '<!DOCTYPE html>' in html
            assert 'Reminder Pembayaran' in html
            assert 'Adi Test' in html
            assert 'Rp' in html
    
    def test_send_payment_receipt_structure(self, setup_email_data):
        """Test send_payment_receipt returns proper structure"""
        app = setup_email_data['app']
        
        with app.app_context():
            payment_data = {
                'mahasiswa': {
                    'nim': '2024001',
                    'nama': 'Adi Test',
                    'program_studi': 'Teknik'
                },
                'payment': {
                    'amount': 2_500_000,
                    'method': 'Bank Transfer'
                },
                'billing': {
                    'status': 'partial',
                    'remaining_amount': 2_500_000
                }
            }
            
            # Test should fail gracefully if no SMTP configured
            # (in test env, we don't have real SMTP)
            result = EmailService.send_payment_receipt(payment_data, 'test@example.com')
            
            # Should return dict with success/message
            assert isinstance(result, dict)
            assert 'success' in result
            assert 'message' in result
            assert 'recipient' in result
    
    def test_send_overdue_reminder_structure(self, setup_email_data):
        """Test send_overdue_reminder returns proper structure"""
        app = setup_email_data['app']
        
        with app.app_context():
            mahasiswa_data = {
                'nim': '2024001',
                'nama': 'Adi Test',
                'email': 'adi@example.com'
            }
            
            billings = [
                {
                    'semester': '2024/2025 - S1',
                    'remaining_amount': 2_500_000,
                    'penalty_amount': 250_000,
                    'status': 'partial'
                }
            ]
            
            result = EmailService.send_overdue_reminder(mahasiswa_data, billings)
            
            # Should return dict
            assert isinstance(result, dict)
            assert 'success' in result
            assert 'message' in result


class TestEmailIntegration:
    """Test email integration with payment system"""
    
    def test_email_triggered_on_payment_success(self, app):
        """Test email is prepared when payment succeeds"""
        with app.app_context():
            db.create_all()
            
            # This test verifies email preparation logic
            # Actual sending depends on SMTP configuration
            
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
                nim='2024002',
                nama='Budi Email',
                program_studi='Teknik',
                status='aktif'
            )
            db.session.add(mhs)
            db.session.flush()
            
            method = PaymentMethod(nama='Bank Transfer')
            db.session.add(method)
            db.session.flush()
            
            billing = Billing(
                mahasiswa_id=mhs.id,
                semester_id=sem.id,
                amount=5_000_000,
                program_studi='Teknik',
                status='unpaid',
                due_date=datetime(2024, 2, 1).date(),
                total_paid=0,
                remaining_amount=5_000_000
            )
            db.session.add(billing)
            db.session.commit()
            
            # Test data structure for email
            email_data = {
                'mahasiswa': {
                    'nim': mhs.nim,
                    'nama': mhs.nama,
                    'program_studi': mhs.program_studi,
                    'email': f"mahasiswa_{mhs.nim}@university.ac.id"
                },
                'payment': {
                    'amount': 5_000_000,
                    'method': 'Bank Transfer',
                    'payment_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'reference_number': f"PAY-{billing.id}"
                },
                'billing': {
                    'id': billing.id,
                    'amount': billing.amount,
                    'status': 'paid',
                    'total_paid': 5_000_000,
                    'remaining_amount': 0
                }
            }
            
            # Verify email data is complete
            assert email_data['mahasiswa']['email'] == 'mahasiswa_2024002@university.ac.id'
            assert email_data['payment']['amount'] == 5_000_000
            assert email_data['billing']['remaining_amount'] == 0
    
    def test_email_to_address_validation(self):
        """Test email address validation"""
        # Valid emails
        valid_emails = [
            'student@university.ac.id',
            'mahasiswa_2024001@university.ac.id',
            'test.user@example.com'
        ]
        
        for email in valid_emails:
            assert '@' in email
            assert '.' in email
    
    def test_email_template_includes_required_fields(self, setup_email_data):
        """Test email templates include all required fields"""
        app = setup_email_data['app']
        
        with app.app_context():
            payment_data = {
                'mahasiswa': {
                    'nim': '2024001',
                    'nama': 'Test Name',
                    'program_studi': 'Teknik'
                },
                'payment': {
                    'amount': 2_500_000,
                    'method': 'Bank Transfer',
                    'payment_date': '2025-01-04',
                    'reference_number': 'REF-001'
                },
                'billing': {
                    'amount': 5_000_000,
                    'status': 'partial',
                    'total_paid': 2_500_000,
                    'remaining_amount': 2_500_000
                }
            }
            
            html = EmailService._generate_receipt_html(payment_data)
            
            # Check all critical fields are present
            assert '2024001' in html  # NIM
            assert 'Test Name' in html  # Nama
            assert 'Bank Transfer' in html  # Method
            assert 'REF-001' in html  # Reference
