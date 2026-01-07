"""
USAGE EXAMPLES & WORKFLOWS

Contoh-contoh praktis untuk menggunakan Sistem Billing/SPP.
"""

# =====================================================
# 1. SETUP AWAL (Initialization)
# =====================================================

def setup_system():
    """
    Langkah-langkah setup awal sistem.
    """
    print("""
    STEP 1: Install dependencies
    $ pip install -r requirements.txt
    
    STEP 2: Setup database
    $ python cli.py seed
    
    Output:
    ✅ Database seeding completed!
    
    📊 Data Summary:
      Mahasiswa: 10
      Semesters: 2
      Payment Methods: 3
    
    STEP 3: Run application
    $ python app.py
    
    Output:
    * Running on http://localhost:5000
    ✅ Job "generate_billing_job" berhasil ditambahkan
    ✅ Scheduler started
    
    STEP 4: Verify setup
    $ python cli.py scheduler-status
    """)


# =====================================================
# 2. SEMESTER MANAGEMENT
# =====================================================

def example_create_semester():
    """
    Contoh: Membuat semester baru
    """
    print("""
    CREATE SEMESTER
    ===============
    
    HTTP Request:
    POST /api/semester
    Content-Type: application/json
    
    {
      "semester_number": 1,
      "tahun_akademik": "2024/2025",
      "start_date": "2024-01-15",
      "end_date": "2024-06-30",
      "is_active": true
    }
    
    Curl Command:
    $ curl -X POST http://localhost:5000/api/semester \\
      -H "Content-Type: application/json" \\
      -d '{
        "semester_number": 1,
        "tahun_akademik": "2024/2025",
        "start_date": "2024-01-15",
        "end_date": "2024-06-30",
        "is_active": true
      }'
    
    Response:
    {
      "success": true,
      "message": "Semester berhasil dibuat",
      "semester": {
        "id": 1,
        "semester_number": 1,
        "tahun_akademik": "2024/2025",
        "start_date": "2024-01-15",
        "is_active": true
      }
    }
    """)


def example_activate_semester():
    """
    Contoh: Activate semester untuk generate billing
    """
    print("""
    ACTIVATE SEMESTER
    =================
    
    $ curl -X PUT http://localhost:5000/api/semester/1/activate
    
    Response:
    {
      "success": true,
      "message": "Semester 2024/2025 S1 berhasil diaktifkan"
    }
    """)


# =====================================================
# 3. BILLING GENERATION
# =====================================================

def example_generate_billing():
    """
    Contoh: Generate billing untuk semua mahasiswa aktif
    """
    print("""
    GENERATE BILLING
    ================
    
    Method 1: Auto Generate (untuk semester aktif)
    $ curl -X POST http://localhost:5000/api/billing/generate-active
    
    Method 2: Specific Semester
    $ curl -X POST http://localhost:5000/api/billing/generate/1
    
    Method 3: CLI Command
    $ python cli.py generate-billing
    
    Response:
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
    
    NOTES:
    - Billing created untuk semua mahasiswa dengan status='aktif'
    - Amount: Teknik=5jt, Ekonomi=4jt
    - Due date: 2 minggu setelah semester start (2024-01-29)
    - Status awal: 'unpaid'
    - Duplicate billing tidak dibuat (check dulu)
    """)


def example_view_billing_status():
    """
    Contoh: Melihat status billing
    """
    print("""
    VIEW BILLING STATUS
    ===================
    
    1. Get All Billings
    $ curl http://localhost:5000/api/billing | python -m json.tool
    
    2. Get Specific Billing
    $ curl http://localhost:5000/api/billing/1
    
    3. Filter by Status
    $ curl "http://localhost:5000/api/billing?status=unpaid"
    $ curl "http://localhost:5000/api/billing?status=partial"
    $ curl "http://localhost:5000/api/billing?status=paid"
    
    4. Filter by Semester
    $ curl "http://localhost:5000/api/billing?semester_id=1"
    
    5. Filter by Mahasiswa
    $ curl "http://localhost:5000/api/billing?mahasiswa_id=5"
    
    6. Get Overdue Billings
    $ curl http://localhost:5000/api/billing/overdue
    
    7. Get Summary
    $ curl http://localhost:5000/api/billing/summary
    
    Response (Billing Detail):
    {
      "id": 1,
      "mahasiswa": {
        "id": 1,
        "nim": "2024001",
        "nama": "Adi Prayogo",
        "program_studi": "Teknik"
      },
      "semester": {
        "id": 1,
        "tahun_akademik": "2024/2025",
        "semester": 1
      },
      "amount": 5000000,
      "status": "unpaid",
      "due_date": "2024-01-29",
      "total_paid": 0,
      "remaining_amount": 5000000
    }
    
    Response (Summary):
    {
      "total_billings": 8,
      "total_amount": 38000000,
      "total_paid": 0,
      "total_unpaid": 38000000,
      "paid_count": 0,
      "unpaid_count": 8,
      "percentage_paid": 0.0
    }
    """)


# =====================================================
# 4. PAYMENT RECORDING
# =====================================================

def example_create_payment_method():
    """
    Contoh: Create payment method
    """
    print("""
    CREATE PAYMENT METHOD
    ====================
    
    $ curl -X POST http://localhost:5000/api/payment/methods \\
      -H "Content-Type: application/json" \\
      -d '{
        "nama": "Bank Transfer",
        "deskripsi": "Transfer melalui ATM atau Mobile Banking"
      }'
    
    Response:
    {
      "success": true,
      "message": "Payment method berhasil dibuat",
      "method": {
        "id": 1,
        "nama": "Bank Transfer"
      }
    }
    
    Available Methods:
    - Bank Transfer
    - E-Wallet
    - Tunai
    - Credit Card (bisa ditambah)
    """)


def example_record_payment():
    """
    Contoh: Record pembayaran dari mahasiswa
    """
    print("""
    RECORD PAYMENT
    ==============
    
    Scenario: Mahasiswa bayar setengah billing
    
    $ curl -X POST http://localhost:5000/api/payment \\
      -H "Content-Type: application/json" \\
      -d '{
        "billing_id": 1,
        "payment_method_id": 1,
        "amount": 2500000,
        "reference_number": "BCA-20241226-001",
        "notes": "Pembayaran cicilan 1"
      }'
    
    Response:
    {
      "success": true,
      "message": "Pembayaran berhasil dicatat",
      "payment": {
        "id": 1,
        "billing_id": 1,
        "amount": 2500000,
        "status": "confirmed"
      }
    }
    
    AUTOMATIC UPDATES:
    - Billing.total_paid = 2500000
    - Billing.remaining_amount = 2500000
    - Billing.status = 'partial' (karena belum lunas)
    
    Langkah 2: Pembayaran sisanya
    $ curl -X POST http://localhost:5000/api/payment \\
      -H "Content-Type: application/json" \\
      -d '{
        "billing_id": 1,
        "payment_method_id": 1,
        "amount": 2500000,
        "reference_number": "BCA-20241227-001"
      }'
    
    AUTOMATIC UPDATES (after 2nd payment):
    - Billing.total_paid = 5000000
    - Billing.remaining_amount = 0
    - Billing.status = 'paid' (LUNAS!)
    """)


def example_view_payment_history():
    """
    Contoh: Melihat history pembayaran
    """
    print("""
    VIEW PAYMENT HISTORY
    ====================
    
    $ curl http://localhost:5000/api/payment/billing/1/history
    
    Response:
    {
      "billing": {
        "id": 1,
        "mahasiswa": {
          "nim": "2024001",
          "nama": "Adi Prayogo"
        },
        "amount": 5000000,
        "status": "paid",
        "total_paid": 5000000,
        "remaining_amount": 0
      },
      "payments": [
        {
          "id": 1,
          "amount": 2500000,
          "payment_date": "2024-12-26 14:30:45",
          "payment_method": "Bank Transfer",
          "status": "confirmed",
          "reference_number": "BCA-20241226-001"
        },
        {
          "id": 2,
          "amount": 2500000,
          "payment_date": "2024-12-27 10:15:30",
          "payment_method": "Bank Transfer",
          "status": "confirmed",
          "reference_number": "BCA-20241227-001"
        }
      ]
    }
    """)


# =====================================================
# 5. MONITORING & REPORTING
# =====================================================

def example_cli_monitoring():
    """
    Contoh: Monitoring menggunakan CLI
    """
    print("""
    MONITORING & REPORTING
    ======================
    
    1. Show All Billings
    $ python cli.py show-billing
    
    Output:
    📋 Daftar Billing:
    
    ID    NIM        Nama                 Program    Amount         Status     Due Date
    -------------------------------------------------------------------------------------------------
    1     2024001    Adi Prayogo          Teknik     Rp5,000,000    unpaid     2024-01-29
    2     2024002    Budi Santoso         Ekonomi    Rp4,000,000    partial    2024-01-29
    ...
    
    2. Show Overdue Billings
    $ python cli.py show-overdue
    
    Output:
    ⚠️  Daftar Billing Overdue:
    
    ID    NIM        Nama                 Amount         Overdue (hari)
    -------------------------------------------------------------------
    1     2024001    Adi Prayogo          Rp5,000,000    331
    
    3. Show Summary
    $ python cli.py show-summary
    
    Output:
    📊 Ringkasan Billing:
    
    Total Billing: 8
    Total Amount: Rp38,000,000
    Total Paid: Rp5,000,000
    Total Unpaid: Rp33,000,000
    Percentage Paid: 13.2%
    Paid Count: 1
    Unpaid Count: 7
    
    4. Scheduler Status
    $ python cli.py scheduler-status
    
    Output:
    📋 Registered Jobs:
       - generate_billing_job: Generate Billing untuk Semester Aktif | Next run: 2024-12-31 01:00:00
    """)


# =====================================================
# 6. SCHEDULER CONFIGURATION
# =====================================================

def example_scheduler_setup():
    """
    Contoh: Konfigurasi scheduler
    """
    print("""
    SCHEDULER CONFIGURATION
    =======================
    
    Default Setup (jalan setiap Minggu jam 01:00):
    ✅ Sudah configured di app.py
    
    Custom Setup - Setup di app.py atau scheduler_config_examples.py:
    
    Option 1: Gasal & Genap specific dates
    ---
    from scheduler_config_examples import setup_semester_jobs_scenario1
    setup_semester_jobs_scenario1(app)
    
    - Semester Gasal: 15 Januari jam 02:00
    - Semester Genap: 1 Agustus jam 02:00
    
    
    Option 2: Multiple dates bulk
    ---
    SchedulerManager.add_multiple_semester_jobs(app, [
        {'month': 1, 'day': 15},   # Semester Gasal
        {'month': 8, 'day': 1},    # Semester Genap
    ])
    
    
    Option 3: Setiap bulan
    ---
    SchedulerManager.add_billing_job_specific_date(app, day=1, month=None)
    # Runs every 1st of each month
    
    
    Scheduler Logs:
    Akan terlihat di console saat app running:
    
    2024-12-31 01:00:00 | INFO | ✅ Billing generation successful
    2024-12-31 01:00:00 | INFO | Created: 8, Skipped: 0
    """)


# =====================================================
# 7. COMPLETE WORKFLOW EXAMPLE
# =====================================================

def example_complete_workflow():
    """
    Contoh: Complete end-to-end workflow
    """
    print("""
    COMPLETE WORKFLOW EXAMPLE
    =========================
    
    SCENARIO: Awal semester baru, generate billing, kemudian mahasiswa membayar
    
    STEP 1: Setup (first time only)
    ─────────────────────────────
    $ pip install -r requirements.txt
    $ python cli.py seed
    $ python app.py
    
    
    STEP 2: Create Semester
    ──────────────────────
    $ curl -X POST http://localhost:5000/api/semester \\
      -H "Content-Type: application/json" \\
      -d '{
        "semester_number": 1,
        "tahun_akademik": "2024/2025",
        "start_date": "2024-01-15",
        "end_date": "2024-06-30",
        "is_active": true
      }'
    
    
    STEP 3: Activate Semester (optional, if not set is_active=true)
    ──────────────────────────────────────────────────────────────
    $ curl -X PUT http://localhost:5000/api/semester/1/activate
    
    
    STEP 4: Generate Billing (manual atau tunggu scheduler)
    ──────────────────────────────────────────────────────
    $ curl -X POST http://localhost:5000/api/billing/generate-active
    
    Response: 8 billing created
    
    
    STEP 5: Check Billing Status
    ─────────────────────────────
    $ curl http://localhost:5000/api/billing/summary
    
    Total: 38jt, Paid: 0, Unpaid: 38jt
    
    
    STEP 6: Mahasiswa Bayar (Adi = 5jt, Budi = 4jt)
    ───────────────────────────────────────────────
    
    Adi bayar penuh:
    $ curl -X POST http://localhost:5000/api/payment \\
      -H "Content-Type: application/json" \\
      -d '{
        "billing_id": 1,
        "payment_method_id": 1,
        "amount": 5000000,
        "reference_number": "BCA-AW-001"
      }'
    
    Status: "paid" ✅
    
    
    Budi bayar cicilan (2jt):
    $ curl -X POST http://localhost:5000/api/payment \\
      -H "Content-Type: application/json" \\
      -d '{
        "billing_id": 2,
        "payment_method_id": 1,
        "amount": 2000000,
        "reference_number": "TRANSFER-BW-001"
      }'
    
    Status: "partial" ⚠️
    Remaining: 2jt
    
    
    STEP 7: Check Updated Summary
    ──────────────────────────────
    $ curl http://localhost:5000/api/billing/summary
    
    Total: 38jt, Paid: 7jt, Unpaid: 31jt, Percentage: 18.4%
    
    
    STEP 8: View Payment History
    ────────────────────────────
    $ curl http://localhost:5000/api/payment/billing/1/history
    
    Billing status: "paid"
    Payments: [Rp5.000.000 on 2024-12-26]
    
    
    STEP 9: Monitor
    ──────────────
    $ python cli.py show-summary
    $ python cli.py show-overdue
    $ python cli.py scheduler-status
    
    ✅ WORKFLOW COMPLETE!
    """)


# =====================================================
# 8. ERROR HANDLING EXAMPLES
# =====================================================

def example_error_handling():
    """
    Contoh: Handling errors dan edge cases
    """
    print("""
    ERROR HANDLING
    ==============
    
    ERROR 1: Duplicate Billing
    ──────────────────────────
    $ curl -X POST http://localhost:5000/api/billing/generate/1
    $ curl -X POST http://localhost:5000/api/billing/generate/1
    
    First response: created_count = 8
    Second response: created_count = 0, skipped_count = 8
    ✅ Sistem automatically prevent duplicates
    
    
    ERROR 2: Invalid Payment Amount (lebih dari sisa)
    ─────────────────────────────────────────────────
    Billing: 5jt
    Payment attempt: 6jt
    
    Response:
    {
      "success": false,
      "message": "Jumlah pembayaran melebihi sisa tagihan (Rp5.000.000)"
    }
    
    ✅ Sistem automatically validate amount
    
    
    ERROR 3: Non-existent Billing
    ────────────────────────────
    $ curl http://localhost:5000/api/billing/999
    
    Response: 404 Not Found
    
    ✅ Proper HTTP status codes
    
    
    ERROR 4: Missing Semester
    ───────────────────────
    $ curl -X POST http://localhost:5000/api/billing/generate/999
    
    Response:
    {
      "success": false,
      "message": "Semester dengan ID 999 tidak ditemukan"
    }
    
    ✅ Descriptive error messages
    
    
    ERROR 5: Database Error
    ──────────────────────
    $ python cli.py seed  # Reset & try again
    
    ✅ Built-in recovery mechanism
    """)


# =====================================================
# 9. PERFORMANCE TIPS
# =====================================================

def example_performance_tips():
    """
    Contoh: Tips untuk optimize performance
    """
    print("""
    PERFORMANCE TIPS
    ================
    
    TIP 1: Use Pagination (future enhancement)
    ──────────────────────────────────────────
    GET /api/billing?page=1&limit=50
    
    TIP 2: Filter untuk query lebih cepat
    ────────────────────────────────────
    GET /api/billing?semester_id=1&status=unpaid
    
    Instead of:
    GET /api/billing  (get ALL, then filter client-side)
    
    
    TIP 3: Use Database Indexing
    ────────────────────────────
    Models sudah punya primary keys & foreign keys
    Untuk production, add indexes:
    
    CREATE INDEX idx_billing_mahasiswa ON billing(mahasiswa_id);
    CREATE INDEX idx_billing_semester ON billing(semester_id);
    CREATE INDEX idx_billing_status ON billing(status);
    
    
    TIP 4: Cache Scheduler Jobs
    ───────────────────────────
    SchedulerManager already handles this efficiently
    
    
    TIP 5: Use PostgreSQL for Production
    ────────────────────────────────────
    Edit .env:
    DATABASE_URL=postgresql://user:pass@localhost/spp
    """)


# =====================================================
# RUN EXAMPLES
# =====================================================

if __name__ == '__main__':
    examples = {
        '1': ('Setup Awal', setup_system),
        '2': ('Create Semester', example_create_semester),
        '3': ('Activate Semester', example_activate_semester),
        '4': ('Generate Billing', example_generate_billing),
        '5': ('View Billing', example_view_billing_status),
        '6': ('Create Payment Method', example_create_payment_method),
        '7': ('Record Payment', example_record_payment),
        '8': ('Payment History', example_view_payment_history),
        '9': ('CLI Monitoring', example_cli_monitoring),
        '10': ('Scheduler Setup', example_scheduler_setup),
        '11': ('Complete Workflow', example_complete_workflow),
        '12': ('Error Handling', example_error_handling),
        '13': ('Performance Tips', example_performance_tips),
    }
    
    print("=" * 60)
    print("BILLING SYSTEM - USAGE EXAMPLES")
    print("=" * 60)
    print("\nAvailable Examples:\n")
    
    for key, (title, _) in examples.items():
        print(f"  {key}. {title}")
    
    print("\nUsage: python usage_examples.py <number>")
    print("Example: python usage_examples.py 1")
    print("\nOr view this file directly untuk lihat semua examples.")
    print("=" * 60)
