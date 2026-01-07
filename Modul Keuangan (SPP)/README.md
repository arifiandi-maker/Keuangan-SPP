# Sistem Billing/SPP untuk Institusi Pendidikan

Sistem ini mengelola billing dan pembayaran SPP (Sumbangan Pengembangan Pendidikan) untuk mahasiswa universitas dengan fitur automated scheduling menggunakan APScheduler.

## 📋 Fitur

### 1. **Generate Billing Otomatis**
- Setiap awal semester, billing otomatis dibuat untuk semua mahasiswa aktif
- Amount berdasarkan program studi:
  - **Teknik**: Rp 5.000.000
  - **Ekonomi**: Rp 4.000.000
- Due date: 2 minggu setelah semester mulai
- Status awal: `unpaid`

### 2. **Scheduled Jobs (APScheduler)**
- Job otomatis berjalan sesuai jadwal yang dikonfigurasi
- Dapat dikustomisasi untuk tanggal/waktu spesifik setiap semester
- Logging lengkap untuk setiap eksekusi

### 3. **Payment Management**
- Catat pembayaran dari mahasiswa
- Dukungan multiple payment methods (Bank Transfer, E-Wallet, Tunai, dll)
- Automatic status update (unpaid → partial → paid)
- Payment history tracking

### 4. **Reporting & Analytics**
- Daftar billing overdue
- Summary statistik pembayaran
- Tracking per mahasiswa per semester

---

## 🗄️ Database Schema

### Tabel: `mahasiswa`
```sql
id, nim, nama, program_studi, status, tahun_masuk, created_at
```
- **status**: 'aktif', 'non-aktif', 'lulus'
- **program_studi**: 'Teknik', 'Ekonomi'

### Tabel: `semester`
```sql
id, semester_number, tahun_akademik, start_date, end_date, is_active, created_at
```
- **semester_number**: 1 (gasal), 2 (genap)
- **tahun_akademik**: '2024/2025'

### Tabel: `billing`
```sql
id, mahasiswa_id, semester_id, amount, program_studi, status, 
issue_date, due_date, total_paid, remaining_amount, created_at, updated_at
```
- **amount**: Jumlah yang harus dibayar
- **status**: 'unpaid', 'partial', 'paid'
- **remaining_amount**: Jumlah sisa tagihan

### Tabel: `payment`
```sql
id, billing_id, payment_method_id, amount, payment_date, status, 
reference_number, notes, created_at, updated_at
```
- **status**: 'pending', 'confirmed', 'failed'
- **reference_number**: No rekening, no transfer, dll

### Tabel: `payment_method`
```sql
id, nama, deskripsi, is_active
```
- **nama**: 'Bank Transfer', 'E-Wallet', 'Tunai', dll

---

## 🚀 Setup & Installation

### Python Version
- Recommended: Python 3.11.x
- Known issue: Python 3.14 has incompatibilities with some SQLAlchemy/Alembic versions; use 3.11 for smooth development/testing.

### 1. Install Dependencies
```powershell
py -3.11 -m venv .venv
& .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### 2. Seed Database (Initial Data)
```powershell
python cli.py seed
```

Ini akan membuat:
- 10 mahasiswa (8 aktif, 2 non-aktif)
- 2 semester (Semester 1 & 2 tahun akademik 2024/2025)
- 3 payment methods

### 3. Run Application
```powershell
python app.py
```

Aplikasi akan berjalan di `http://localhost:5000`
Scheduler otomatis akan start bersama aplikasi.

---

## 📡 API Endpoints

### Billing Management

#### Generate Billing untuk Semester Aktif
```
POST /api/billing/generate-active
```
**Response:**
```json
{
  "success": true,
  "message": "Billing berhasil dibuat untuk 8 mahasiswa",
  "created_count": 8,
  "skipped_count": 0,
  "due_date": "2024-01-29",
  "semester": {
    "id": 1,
    "tahun_akademik": "2024/2025",
    "semester": 1
  }
}
```

#### Generate Billing untuk Semester Tertentu
```
POST /api/billing/generate/<semester_id>
```

#### Get Semua Billing (dengan filter)
```
GET /api/billing
GET /api/billing?status=unpaid
GET /api/billing?semester_id=1
GET /api/billing?mahasiswa_id=5
```

#### Get Detail Billing
```
GET /api/billing/<billing_id>
```

#### Get Summary Billing
```
GET /api/billing/summary
GET /api/billing/summary?semester_id=1
```

Response:
```json
{
  "total_billings": 8,
  "total_amount": 38000000,
  "total_paid": 15000000,
  "total_unpaid": 23000000,
  "paid_count": 2,
  "unpaid_count": 6,
  "percentage_paid": 39.5
}
```

#### Get Billing Overdue
```
GET /api/billing/overdue
```

---

### Semester Management

#### Get Semua Semester
```
GET /api/semester
```

#### Create Semester Baru
```
POST /api/semester
Content-Type: application/json

{
  "semester_number": 1,
  "tahun_akademik": "2024/2025",
  "start_date": "2024-01-15",
  "end_date": "2024-06-30",
  "is_active": true
}
```

#### Activate Semester
```
PUT /api/semester/<semester_id>/activate
```

---

### Payment Management

#### Get Semua Payment Methods
```
GET /api/payment/methods
```

#### Create Payment Method
```
POST /api/payment/methods
Content-Type: application/json

{
  "nama": "Bank Transfer",
  "deskripsi": "Transfer melalui ATM atau Mobile Banking"
}
```

#### Create Payment (Catat Pembayaran)
```
POST /api/payment
Content-Type: application/json

{
  "billing_id": 1,
  "payment_method_id": 1,
  "amount": 5000000,
  "reference_number": "BCA-123456789",
  "notes": "Pembayaran cicilan"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Pembayaran berhasil dicatat",
  "payment": {
    "id": 1,
    "billing_id": 1,
    "amount": 5000000,
    "status": "confirmed"
  }
}
```

#### Get Payment History untuk Billing
```
GET /api/payment/billing/<billing_id>/history
```

#### Cancel Payment
```
PUT /api/payment/<payment_id>/cancel
```

---

## 🛠️ CLI Commands

### Seed Database
```bash
python cli.py seed
```

### Generate Billing untuk Semester Aktif
```bash
python cli.py generate-billing
```

### Generate Billing untuk Semester Tertentu
```bash
python cli.py generate-billing --sem 1
```

### Show Semua Billing
```bash
python cli.py show-billing
```

### Show Billing Overdue
```bash
python cli.py show-overdue
```

### Show Summary
```bash
python cli.py show-summary
```

### Show Scheduler Status
```bash
python cli.py scheduler-status
```

---

## ⏰ Scheduler Configuration

### Default Job
Job dijalankan setiap **Minggu jam 01:00** (dapat dikustomisasi).

### Customize Scheduler
Edit di `app.py`:

```python
# Jalankan job di awal setiap bulan Januari (Semester Gasal)
SchedulerManager.add_billing_job_specific_date(app, day=15, month=1, hour=1, minute=0)

# Jalankan job di awal setiap bulan Agustus (Semester Genap)
SchedulerManager.add_billing_job_specific_date(app, day=1, month=8, hour=1, minute=0)
```

### Multi-Semester Setup
```python
semester_dates = [
    {'month': 1, 'day': 15, 'semester_id': 1},   # Semester Gasal
    {'month': 8, 'day': 1, 'semester_id': 2},    # Semester Genap
]
SchedulerManager.add_multiple_semester_jobs(app, semester_dates)
```

---

## 📝 Business Logic

### Generate Billing Flow
1. Ambil semester yang sedang aktif
2. Query semua mahasiswa dengan status 'aktif'
3. Cek apakah sudah ada billing untuk mahasiswa+semester tersebut
4. Jika belum, buat billing baru dengan:
   - Amount berdasarkan program_studi
   - Due date = start_date + 14 hari
   - Status = 'unpaid'
5. Commit ke database

### Payment & Status Update Flow
1. User membuat payment record
2. Amount pembayaran dicek (tidak boleh > remaining_amount)
3. Payment status set ke 'confirmed'
4. Billing status di-update:
   - Jika total_paid == amount → status = 'paid'
   - Jika total_paid > 0 && total_paid < amount → status = 'partial'
   - Jika total_paid == 0 → status = 'unpaid'

---

## 🔐 Security Notes

- Implementasi authentication & authorization sesuai kebutuhan
- Validate semua input user di endpoint
- Use prepared statements untuk SQL queries (SQLAlchemy ORM sudah handle ini)
- Add rate limiting untuk production

---

## 📊 Example Usage

### Scenario: Semester Gasal Baru Dimulai

1. **Create Semester**
```bash
curl -X POST http://localhost:5000/api/semester \
  -H "Content-Type: application/json" \
  -d '{
    "semester_number": 1,
    "tahun_akademik": "2024/2025",
    "start_date": "2024-01-15",
    "end_date": "2024-06-30",
    "is_active": true
  }'
```

2. **Activate Semester** (otomatis jika is_active=true, tapi bisa juga)
```bash
curl -X PUT http://localhost:5000/api/semester/1/activate
```

3. **Manual Generate Billing** (atau tunggu scheduler)
```bash
curl -X POST http://localhost:5000/api/billing/generate-active
```

4. **Check Billing Status**
```bash
curl http://localhost:5000/api/billing/summary
```

5. **Mahasiswa Bayar**
```bash
curl -X POST http://localhost:5000/api/payment \
  -H "Content-Type: application/json" \
  -d '{
    "billing_id": 1,
    "payment_method_id": 1,
    "amount": 5000000,
    "reference_number": "BCA-20240115-001"
  }'
```

6. **Check Billing Status Update**
```bash
curl http://localhost:5000/api/billing/1
```

---

## 🐛 Troubleshooting

### Scheduler tidak running
- Check logs di console
- Pastikan APScheduler sudah terinstall: `pip install APScheduler`
- Lihat status dengan: `python cli.py scheduler-status`

### Billing tidak terbuat
- Check apakah ada semester aktif: `curl http://localhost:5000/api/semester`
- Check apakah ada mahasiswa aktif di database
- Manual trigger: `python cli.py generate-billing`

### Database error
- Reset database: `python cli.py seed`
- Check file `spp.db` (SQLite default)

---

## 📚 Tech Stack

- **Framework**: Flask
- **Database**: SQLAlchemy (SQLite default, bisa PostgreSQL/MySQL)
- **Scheduler**: APScheduler
- **ORM**: Flask-SQLAlchemy
- **Migration**: Flask-Migrate

---

## 📈 Future Enhancements

- [ ] Automated payment reminders (email/SMS)
- [ ] Integration dengan payment gateway (Midtrans, Xendit, dll)
- [ ] Dashboard analytics
- [ ] Late fee calculation
- [ ] Scholarship management
- [ ] Multi-currency support
- [ ] Export to Excel/PDF
- [ ] Notification system

---

**Created for**: Sistem Keuangan SPP Institusi Pendidikan
**Version**: 1.0.0
**Last Updated**: December 2024
