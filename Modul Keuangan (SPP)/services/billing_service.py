from datetime import datetime, timedelta
from models import db, Billing, Mahasiswa, Semester, PaymentMethod, Payment

class BillingService:
    """
    Service untuk mengelola billing/SPP mahasiswa
    """
    
    # Tarif SPP berdasarkan program studi
    BILLING_RATES = {
        'Teknik': 5_000_000,      # 5 juta
        'Ekonomi': 4_000_000,     # 4 juta
    }
    
    # Konfigurasi denda
    DEFAULT_PENALTY_RATE = 50_000  # Rp 50,000 per hari
    MAX_PENALTY_PERCENTAGE = 50     # Maksimal 50% dari amount
    
    @staticmethod
    def generate_billing_for_semester(semester_id):
        """
        Generate billing untuk semua mahasiswa aktif pada semester tertentu.
        
        Args:
            semester_id: ID semester untuk generate billing
            
        Returns:
            dict: Info jumlah billing yang berhasil dibuat
        """
        # Ambil data semester
        semester = Semester.query.get(semester_id)
        if not semester:
            raise ValueError(f"Semester dengan ID {semester_id} tidak ditemukan")
        
        # Ambil semua mahasiswa dengan status 'aktif'
        active_students = Mahasiswa.query.filter_by(status='aktif').all()
        
        if not active_students:
            return {
                'success': True,
                'message': 'Tidak ada mahasiswa aktif untuk billing',
                'created_count': 0
            }
        
        created_count = 0
        skipped_count = 0
        errors = []
        
        # Due date: 2 minggu setelah semester start
        due_date = semester.start_date + timedelta(days=14)
        
        for student in active_students:
            try:
                # Cek apakah sudah ada billing untuk mahasiswa ini di semester ini
                existing_billing = Billing.query.filter_by(
                    mahasiswa_id=student.id,
                    semester_id=semester.id
                ).first()
                
                if existing_billing:
                    skipped_count += 1
                    continue
                
                # Ambil tarif berdasarkan program studi
                amount = BillingService.BILLING_RATES.get(student.program_studi)
                if not amount:
                    errors.append(f"Program studi '{student.program_studi}' tidak valid untuk {student.nim}")
                    continue
                
                # Buat billing baru
                new_billing = Billing(
                    mahasiswa_id=student.id,
                    semester_id=semester.id,
                    amount=amount,
                    program_studi=student.program_studi,
                    status='unpaid',
                    due_date=due_date,
                    remaining_amount=amount
                )
                
                db.session.add(new_billing)
                created_count += 1
                
            except Exception as e:
                errors.append(f"Error untuk {student.nim}: {str(e)}")
        
        # Commit semua perubahan
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return {
                'success': False,
                'message': f'Gagal menyimpan billing: {str(e)}',
                'created_count': 0,
                'errors': errors
            }
        
        return {
            'success': True,
            'message': f'Billing berhasil dibuat untuk {created_count} mahasiswa',
            'created_count': created_count,
            'skipped_count': skipped_count,
            'errors': errors if errors else None,
            'due_date': due_date.strftime('%Y-%m-%d'),
            'semester': {
                'id': semester.id,
                'tahun_akademik': semester.tahun_akademik,
                'semester': semester.semester_number
            }
        }
    
    @staticmethod
    def generate_billing_for_active_semester():
        """
        Generate billing untuk semester aktif saat ini.
        Metode ini dipanggil oleh scheduler setiap awal semester.
        
        Returns:
            dict: Info hasil generate billing
        """
        # Ambil semester yang sedang aktif
        active_semester = Semester.query.filter_by(is_active=True).first()
        
        if not active_semester:
            return {
                'success': False,
                'message': 'Tidak ada semester aktif saat ini'
            }
        
        # Generate billing untuk semester aktif
        return BillingService.generate_billing_for_semester(active_semester.id)
    
    @staticmethod
    def update_billing_status(billing_id):
        """
        Update status billing berdasarkan jumlah pembayaran.
        
        Args:
            billing_id: ID billing
        """
        billing = Billing.query.get(billing_id)
        if not billing:
            raise ValueError(f"Billing dengan ID {billing_id} tidak ditemukan")
        
        # Hitung total pembayaran menggunakan query langsung agar tidak terkena cache relationship
        total_paid = sum(
            p.amount for p in Payment.query.filter_by(billing_id=billing.id, status='confirmed').all()
        )

        billing.total_paid = total_paid
        billing.remaining_amount = billing.amount - total_paid

        # Update status
        if billing.remaining_amount == 0:
            billing.status = 'paid'
        elif billing.remaining_amount < billing.amount:
            billing.status = 'partial'
        else:
            billing.status = 'unpaid'

        db.session.commit()
    
    @staticmethod
    def get_student_billing(student_id, semester_id=None):
        """
        Ambil billing mahasiswa, optionally untuk semester tertentu.
        
        Args:
            student_id: ID mahasiswa
            semester_id: Optional ID semester
            
        Returns:
            list: Daftar billing
        """
        query = Billing.query.filter_by(mahasiswa_id=student_id)
        
        if semester_id:
            query = query.filter_by(semester_id=semester_id)
        
        return query.all()
    
    @staticmethod
    def get_overdue_billings():
        """
        Ambil semua billing yang sudah melewati due date dan belum dibayar.
        
        Returns:
            list: Daftar billing yang overdue
        """
        today = datetime.now().date()
        
        overdue = Billing.query.filter(
            Billing.due_date < today,
            Billing.status.in_(['unpaid', 'partial'])
        ).all()
        
        return overdue
    
    @staticmethod
    def get_billing_summary(semester_id=None):
        """
        Ambil ringkasan billing (total, paid, unpaid).
        
        Args:
            semester_id: Optional ID semester
            
        Returns:
            dict: Summary billing
        """
        query = Billing.query
        
        if semester_id:
            query = query.filter_by(semester_id=semester_id)
        
        billings = query.all()
        
        total_amount = sum(b.amount for b in billings)
        total_paid = sum(b.total_paid for b in billings)
        total_unpaid = sum(b.remaining_amount for b in billings)
        
        unpaid_count = len([b for b in billings if b.status in ['unpaid', 'partial']])
        paid_count = len([b for b in billings if b.status == 'paid'])
        
        return {
            'total_billings': len(billings),
            'total_amount': total_amount,
            'total_paid': total_paid,
            'total_unpaid': total_unpaid,
            'paid_count': paid_count,
            'unpaid_count': unpaid_count,
            'percentage_paid': (total_paid / total_amount * 100) if total_amount > 0 else 0
        }    
    @staticmethod
    def calculate_penalty(billing_id):
        """
        Hitung denda keterlambatan untuk billing yang overdue.
        Denda = penalty_rate × hari_keterlambatan
        Maximum denda = 50% dari amount
        
        Args:
            billing_id: ID billing
            
        Returns:
            dict: Info penalty calculation
        """
        billing = Billing.query.get(billing_id)
        if not billing:
            raise ValueError(f"Billing dengan ID {billing_id} tidak ditemukan")
        
        today = datetime.now().date()
        
        # Cek apakah overdue
        if billing.due_date >= today:
            return {
                'success': True,
                'message': 'Billing belum jatuh tempo',
                'penalty_amount': 0,
                'days_overdue': 0,
                'billing_status': billing.status
            }
        
        # Hitung hari keterlambatan
        days_overdue = (today - billing.due_date).days
        
        # Hitung denda
        penalty_rate = billing.penalty_rate or BillingService.DEFAULT_PENALTY_RATE
        calculated_penalty = penalty_rate * days_overdue
        
        # Cap denda maksimal 50% dari amount
        max_penalty = int(billing.amount * BillingService.MAX_PENALTY_PERCENTAGE / 100)
        final_penalty = min(calculated_penalty, max_penalty)
        
        # Update billing
        billing.penalty_amount = final_penalty
        db.session.commit()
        
        return {
            'success': True,
            'message': f'Denda dihitung untuk {days_overdue} hari keterlambatan',
            'penalty_amount': final_penalty,
            'penalty_rate': penalty_rate,
            'days_overdue': days_overdue,
            'max_penalty': max_penalty,
            'billing': {
                'id': billing.id,
                'amount': billing.amount,
                'total_with_penalty': billing.remaining_amount + final_penalty,
                'status': billing.status
            }
        }
    
    @staticmethod
    def calculate_all_penalties():
        """
        Hitung denda untuk semua billing yang overdue.
        Digunakan untuk batch processing (scheduler).
        
        Returns:
            dict: Summary hasil perhitungan
        """
        overdue_billings = BillingService.get_overdue_billings()
        
        if not overdue_billings:
            return {
                'success': True,
                'message': 'Tidak ada billing overdue',
                'processed_count': 0
            }
        
        processed_count = 0
        errors = []
        
        for billing in overdue_billings:
            try:
                BillingService.calculate_penalty(billing.id)
                processed_count += 1
            except Exception as e:
                errors.append(f"Billing {billing.id}: {str(e)}")
        
        return {
            'success': True,
            'message': f'Denda dihitung untuk {processed_count} billing',
            'processed_count': processed_count,
            'total_overdue': len(overdue_billings),
            'errors': errors if errors else None
        }
    
    @staticmethod
    def can_register_krs(mahasiswa_id):
        """
        Cek apakah mahasiswa boleh registrasi KRS.
        Syarat: Tidak ada tunggakan (billing dengan status unpaid/partial).
        
        Args:
            mahasiswa_id: ID mahasiswa
            
        Returns:
            dict: Status eligibility untuk KRS
        """
        mahasiswa = Mahasiswa.query.get(mahasiswa_id)
        if not mahasiswa:
            raise ValueError(f"Mahasiswa dengan ID {mahasiswa_id} tidak ditemukan")
        
        # Cek billing yang belum lunas
        unpaid_billings = Billing.query.filter(
            Billing.mahasiswa_id == mahasiswa_id,
            Billing.status.in_(['unpaid', 'partial'])
        ).all()
        
        if unpaid_billings:
            total_tunggakan = sum(b.remaining_amount + (b.penalty_amount or 0) for b in unpaid_billings)
            
            return {
                'can_register': False,
                'message': 'Mahasiswa memiliki tunggakan pembayaran',
                'mahasiswa': {
                    'id': mahasiswa.id,
                    'nim': mahasiswa.nim,
                    'nama': mahasiswa.nama
                },
                'tunggakan': {
                    'count': len(unpaid_billings),
                    'total_amount': total_tunggakan,
                    'billings': [{
                        'id': b.id,
                        'semester': f"{b.semester.tahun_akademik} - S{b.semester.semester_number}",
                        'amount': b.amount,
                        'remaining': b.remaining_amount,
                        'penalty': b.penalty_amount or 0,
                        'total_due': b.remaining_amount + (b.penalty_amount or 0),
                        'status': b.status
                    } for b in unpaid_billings]
                }
            }
        
        return {
            'can_register': True,
            'message': 'Mahasiswa dapat melakukan registrasi KRS',
            'mahasiswa': {
                'id': mahasiswa.id,
                'nim': mahasiswa.nim,
                'nama': mahasiswa.nama
            },
            'tunggakan': {
                'count': 0,
                'total_amount': 0
            }
        }