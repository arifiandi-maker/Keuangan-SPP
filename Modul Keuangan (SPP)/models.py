from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy(session_options={"expire_on_commit": False})

# ===========================
# MAHASISWA MODEL (Reference)
# ===========================
class Mahasiswa(db.Model):
    __tablename__ = 'mahasiswa'
    
    id = db.Column(db.Integer, primary_key=True)
    nim = db.Column(db.String(20), unique=True, nullable=False)
    nama = db.Column(db.String(100), nullable=False)
    program_studi = db.Column(db.String(50), nullable=False)  # 'Teknik' atau 'Ekonomi'
    status = db.Column(db.String(20), default='aktif')  # 'aktif', 'non-aktif', 'lulus'
    tahun_masuk = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    billings = db.relationship('Billing', backref='mahasiswa', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Mahasiswa {self.nim} - {self.nama}>'


# ===========================
# SEMESTER MODEL
# ===========================
class Semester(db.Model):
    __tablename__ = 'semester'
    
    id = db.Column(db.Integer, primary_key=True)
    semester_number = db.Column(db.Integer, nullable=False)  # 1, 2, 3, ...
    tahun_akademik = db.Column(db.String(10), nullable=False)  # '2023/2024', '2024/2025'
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    billings = db.relationship('Billing', backref='semester', lazy=True)
    
    def __repr__(self):
        return f'<Semester {self.tahun_akademik} - S{self.semester_number}>'


# ===========================
# PAYMENT METHOD MODEL
# ===========================
class PaymentMethod(db.Model):
    __tablename__ = 'payment_method'
    
    id = db.Column(db.Integer, primary_key=True)
    nama = db.Column(db.String(50), unique=True, nullable=False)  # 'Bank Transfer', 'E-Wallet', 'Tunai'
    deskripsi = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    
    payments = db.relationship('Payment', backref='payment_method', lazy=True)
    
    def __repr__(self):
        return f'<PaymentMethod {self.nama}>'


# ===========================
# BILLING MODEL
# ===========================
class Billing(db.Model):
    __tablename__ = 'billing'
    
    id = db.Column(db.Integer, primary_key=True)
    mahasiswa_id = db.Column(db.Integer, db.ForeignKey('mahasiswa.id'), nullable=False)
    semester_id = db.Column(db.Integer, db.ForeignKey('semester.id'), nullable=False)
    
    # Jumlah berdasarkan program studi
    amount = db.Column(db.Integer, nullable=False)  # Dalam Rupiah (5,000,000 atau 4,000,000)
    program_studi = db.Column(db.String(50), nullable=False)  # Copy dari mahasiswa
    
    # Status billing
    status = db.Column(db.String(20), default='unpaid')  # 'unpaid', 'partial', 'paid'
    
    # Tanggal
    issue_date = db.Column(db.DateTime, default=datetime.utcnow)
    due_date = db.Column(db.Date, nullable=False)  # 2 minggu setelah semester start
    
    # Pembayaran
    total_paid = db.Column(db.Integer, default=0)
    remaining_amount = db.Column(db.Integer, nullable=False)
    
    # Denda keterlambatan
    penalty_amount = db.Column(db.Integer, default=0)  # Denda yang sudah dihitung
    penalty_rate = db.Column(db.Integer, default=50_000)  # Denda per hari (default: Rp 50,000)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    payments = db.relationship('Payment', backref='billing', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Billing {self.id} - {self.mahasiswa.nim} - Rp{self.amount:,.0f}>'


# ===========================
# PAYMENT MODEL
# ===========================
class Payment(db.Model):
    __tablename__ = 'payment'
    
    id = db.Column(db.Integer, primary_key=True)
    billing_id = db.Column(db.Integer, db.ForeignKey('billing.id'), nullable=False)
    payment_method_id = db.Column(db.Integer, db.ForeignKey('payment_method.id'), nullable=False)
    
    # Detail pembayaran
    amount = db.Column(db.Integer, nullable=False)  # Jumlah yang dibayarkan
    payment_date = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Status
    status = db.Column(db.String(20), default='confirmed')  # 'pending', 'confirmed', 'failed'
    
    # Reference
    reference_number = db.Column(db.String(100), unique=True)  # No rekening, no invoice, dll
    notes = db.Column(db.Text)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Payment {self.id} - Rp{self.amount:,.0f} - {self.status}>'
