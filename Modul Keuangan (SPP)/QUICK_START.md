# QUICK START GUIDE

Panduan cepat untuk setup dan menggunakan Sistem Billing/SPP.

## ⚡ 5 Minutes Setup (Python 3.11 recommended)

### 1. Install Dependencies (1 menit)
```powershell
# Create virtualenv with Python 3.11
py -3.11 -m venv .venv

# Activate (PowerShell)
& .\.venv\Scripts\Activate.ps1

# Install deps
python -m pip install -r requirements.txt
```

### 2. Seed Database (30 detik)
```powershell
python cli.py seed
```

Ini akan membuat:
- 10 mahasiswa (8 aktif)
- 2 semester
- 3 payment methods

### 3. Run Application (30 detik)
```powershell
python app.py
```

Output akan terlihat seperti:
```
 * Running on http://localhost:5000
✅ Job "generate_billing_job" berhasil ditambahkan
✅ Scheduler started
```

### 4. Buat Semester (30 detik)
```powershell
curl -X POST http://localhost:5000/api/semester `
  -H "Content-Type: application/json" `
  -d '{
    "semester_number": 1,
    "tahun_akademik": "2024/2025",
    "start_date": "2024-01-15",
    "end_date": "2024-06-30",
    "is_active": true
  }'
```

### 5. Generate Billing (30 detik)
```powershell
curl -X POST http://localhost:5000/api/billing/generate-active
```

Response:
```json
{
  "success": true,
  "created_count": 8,
  "message": "Billing berhasil dibuat untuk 8 mahasiswa"
}
```

---

## 🎯 Common Tasks

### Task 1: Lihat Semua Billing
```powershell
curl http://localhost:5000/api/billing
```

### Task 2: Lihat Billing Overdue
```powershell
curl http://localhost:5000/api/billing/overdue
```

### Task 3: Lihat Summary
```powershell
curl http://localhost:5000/api/billing/summary
```

### Task 4: Catat Pembayaran Mahasiswa
```powershell
curl -X POST http://localhost:5000/api/payment `
  -H "Content-Type: application/json" `
  -d '{
    "billing_id": 1,
    "payment_method_id": 1,
    "amount": 5000000,
    "reference_number": "BCA-001"
  }'
```

### Task 5: Lihat Detail Pembayaran Billing
```powershell
curl http://localhost:5000/api/payment/billing/1/history
```

---

## 📊 CLI Commands Cheatsheet

| Command | Description |
|---------|-------------|
| `python cli.py seed` | Reset & seed database |
| `python cli.py generate-billing` | Generate billing untuk semester aktif |
| `python cli.py show-billing` | Lihat semua billing |
| `python cli.py show-overdue` | Lihat billing overdue |
| `python cli.py show-summary` | Lihat statistik billing |
| `python cli.py scheduler-status` | Lihat status scheduled jobs |

---

## 🔧 Testing Scheduler

### Check Jobs
```bash
python cli.py scheduler-status
```

### View Logs
Monitor terminal saat app running - scheduler akan print log setiap kali job dijalankan.

---

## 📱 Test Scenario

Ikuti langkah-langkah ini untuk test end-to-end:

### 1. Start Application
```bash
python app.py
```

### 2. Create Semester (in new terminal)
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

### 3. Generate Billing
```bash
curl -X POST http://localhost:5000/api/billing/generate-active
```

### 4. Check Results
```bash
# See all billings
curl http://localhost:5000/api/billing | python -m json.tool

# See summary
curl http://localhost:5000/api/billing/summary | python -m json.tool
```

### 5. Record Payment
```bash
curl -X POST http://localhost:5000/api/payment \
  -H "Content-Type: application/json" \
  -d '{
    "billing_id": 1,
    "payment_method_id": 1,
    "amount": 5000000,
    "reference_number": "TEST-001"
  }'
```

### 6. Verify Billing Updated
```bash
curl http://localhost:5000/api/billing/1 | python -m json.tool
```

Status should change from `unpaid` to `partial` or `paid` depending on amount.

---

## 🐛 Troubleshooting

### Problem: "Database is locked"
**Solution:**
```bash
python cli.py seed  # Reset database
python app.py       # Restart app
```

### Problem: Port 5000 already in use
**Solution:**
```bash
# Change port in app.py:
app.run(debug=True, host='0.0.0.0', port=5001)
```

### Problem: Scheduler not running
**Solution:**
```bash
# Check status
python cli.py scheduler-status

# Restart app
python app.py
```

### Problem: No payment methods
**Solution:**
```bash
curl -X POST http://localhost:5000/api/payment/methods \
  -H "Content-Type: application/json" \
  -d '{
    "nama": "Bank Transfer",
    "deskripsi": "Transfer Bank"
  }'
```

---

## 📖 Next Steps

1. **Read Full Documentation:** [README.md](README.md)
2. **API Reference:** [API_DOCUMENTATION.md](API_DOCUMENTATION.md)
3. **Project Structure:** [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)
4. **Scheduler Configuration:** [scheduler_config_examples.py](scheduler_config_examples.py)

---

## 💡 Pro Tips

### Tip 1: Use Python json.tool for pretty-print
```bash
curl http://localhost:5000/api/billing | python -m json.tool
```

### Tip 2: Save curl responses to file
```bash
curl http://localhost:5000/api/billing > billings.json
```

### Tip 3: Use --data-raw for special characters
```bash
curl -X POST http://localhost:5000/api/payment/methods \
  -H "Content-Type: application/json" \
  --data-raw '{"nama":"E-Wallet Lokal"}'
```

### Tip 4: Check database with Python REPL
```bash
python
>>> from app import create_app, db
>>> from models import Billing
>>> app = create_app()
>>> with app.app_context():
...     billings = Billing.query.all()
...     for b in billings:
...         print(f"{b.id}: {b.mahasiswa.nim} - Rp{b.amount:,}")
```

### Tip 5: Run tests
```powershell
python -m pip install pytest
python -m pytest test_billing.py -v
```

---

## 🚀 Production Checklist

- [ ] Change `debug=False` in app.py
- [ ] Use PostgreSQL instead of SQLite
- [ ] Set secure `SECRET_KEY`
- [ ] Add authentication/authorization
- [ ] Enable HTTPS
- [ ] Setup email notifications
- [ ] Configure production scheduler times
- [ ] Setup logging to file
- [ ] Add rate limiting
- [ ] Setup backup strategy

---

**Version:** 1.0.0  
**Last Updated:** December 2024
