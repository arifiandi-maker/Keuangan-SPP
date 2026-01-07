# API Documentation - Billing System

## Base URL
```
http://localhost:5000
```

---

## 1. SEMESTER MANAGEMENT

### 1.1 Get All Semesters
```
GET /api/semester
```

**Response:**
```json
[
  {
    "id": 1,
    "semester_number": 1,
    "tahun_akademik": "2024/2025",
    "start_date": "2024-01-15",
    "end_date": "2024-06-30",
    "is_active": true,
    "created_at": "2024-12-26"
  }
]
```

---

### 1.2 Create Semester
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

**Response:**
```json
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
```

**Error Response:**
```json
{
  "success": false,
  "message": "Required fields: semester_number, tahun_akademik, start_date, end_date"
}
```

---

### 1.3 Get Semester Detail
```
GET /api/semester/:id
```

**Response:**
```json
{
  "id": 1,
  "semester_number": 1,
  "tahun_akademik": "2024/2025",
  "start_date": "2024-01-15",
  "end_date": "2024-06-30",
  "is_active": true,
  "billing_count": 8
}
```

---

### 1.4 Activate Semester
```
PUT /api/semester/:id/activate
```

**Response:**
```json
{
  "success": true,
  "message": "Semester 2024/2025 S1 berhasil diaktifkan"
}
```

---

### 1.5 Delete Semester
```
DELETE /api/semester/:id
```

**Response:**
```json
{
  "success": true,
  "message": "Semester berhasil dihapus"
}
```

---

## 2. BILLING MANAGEMENT

### 2.1 Generate Billing for Active Semester
```
POST /api/billing/generate-active
```

**Description:** Generate billing untuk semua mahasiswa aktif di semester yang sedang aktif.

**Response:**
```json
{
  "success": true,
  "message": "Billing berhasil dibuat untuk 8 mahasiswa",
  "created_count": 8,
  "skipped_count": 0,
  "errors": null,
  "due_date": "2024-01-29",
  "semester": {
    "id": 1,
    "tahun_akademik": "2024/2025",
    "semester": 1
  }
}
```

---

### 2.2 Generate Billing for Specific Semester
```
POST /api/billing/generate/:semester_id
```

**Response:** (Same as 2.1)

---

### 2.3 Get All Billings
```
GET /api/billing
```

**Query Parameters:**
- `semester_id` (optional): Filter by semester
- `status` (optional): Filter by status (unpaid, partial, paid)
- `mahasiswa_id` (optional): Filter by mahasiswa

**Examples:**
```
GET /api/billing
GET /api/billing?semester_id=1
GET /api/billing?status=unpaid
GET /api/billing?mahasiswa_id=5
GET /api/billing?status=unpaid&semester_id=1
```

**Response:**
```json
[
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
]
```

---

### 2.4 Get Billing Detail
```
GET /api/billing/:id
```

**Response:**
```json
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
  "status": "partial",
  "issue_date": "2024-12-26",
  "due_date": "2024-01-29",
  "total_paid": 2500000,
  "remaining_amount": 2500000,
  "payments": [
    {
      "id": 1,
      "amount": 2500000,
      "payment_date": "2024-12-26",
      "payment_method": "Bank Transfer",
      "status": "confirmed",
      "reference_number": "BCA-123456"
    }
  ]
}
```

---

### 2.5 Get Billing Summary
```
GET /api/billing/summary
```

**Query Parameters:**
- `semester_id` (optional): Filter by specific semester

**Response:**
```json
{
  "total_billings": 8,
  "total_amount": 38000000,
  "total_paid": 15000000,
  "total_unpaid": 23000000,
  "paid_count": 2,
  "unpaid_count": 6,
  "percentage_paid": 39.47
}
```

---

### 2.6 Get Overdue Billings
```
GET /api/billing/overdue
```

**Response:**
```json
[
  {
    "id": 1,
    "mahasiswa": {
      "nim": "2024001",
      "nama": "Adi Prayogo"
    },
    "amount": 5000000,
    "status": "unpaid",
    "due_date": "2024-01-29",
    "remaining_amount": 5000000,
    "days_overdue": 331
  }
]
```

---

## 3. PAYMENT METHOD MANAGEMENT

### 3.1 Get All Payment Methods
```
GET /api/payment/methods
```

**Response:**
```json
[
  {
    "id": 1,
    "nama": "Bank Transfer",
    "deskripsi": "Transfer melalui ATM atau Mobile Banking",
    "is_active": true
  },
  {
    "id": 2,
    "nama": "E-Wallet",
    "deskripsi": "Pembayaran melalui e-wallet",
    "is_active": true
  }
]
```

---

### 3.2 Create Payment Method
```
POST /api/payment/methods
Content-Type: application/json

{
  "nama": "Bank Transfer",
  "deskripsi": "Transfer melalui ATM atau Mobile Banking",
  "is_active": true
}
```

**Response:**
```json
{
  "success": true,
  "message": "Payment method berhasil dibuat",
  "method": {
    "id": 1,
    "nama": "Bank Transfer"
  }
}
```

---

## 4. PAYMENT MANAGEMENT

### 4.1 Get All Payments
```
GET /api/payment
```

**Query Parameters:**
- `billing_id` (optional): Filter by billing
- `status` (optional): Filter by status (pending, confirmed, failed)

**Examples:**
```
GET /api/payment
GET /api/payment?billing_id=1
GET /api/payment?status=confirmed
```

**Response:**
```json
[
  {
    "id": 1,
    "billing_id": 1,
    "amount": 2500000,
    "payment_date": "2024-12-26",
    "payment_method": "Bank Transfer",
    "status": "confirmed",
    "reference_number": "BCA-20241226-001"
  }
]
```

---

### 4.2 Create Payment (Record Payment)
```
POST /api/payment
Content-Type: application/json

{
  "billing_id": 1,
  "payment_method_id": 1,
  "amount": 5000000,
  "reference_number": "BCA-20241226-001",
  "notes": "Pembayaran cicilan"
}
```

**Notes:**
- `billing_id` dan `payment_method_id` harus valid
- `amount` tidak boleh melebihi `remaining_amount` dari billing
- Status pembayaran otomatis di-update

---

### 4.6 Webhook (Payment Gateway)
```
POST /api/payment/webhook
Headers:
  X-Signature: <hex(HMAC-SHA256(secret, raw_body))>
Body (JSON):
{
  "transaction_id": "TX-001",
  "billing_id": 1,
  "amount": 5000000,
  "status": "success",         // success | settlement | paid | failed | cancelled
  "method": "Bank Transfer"
}
```

**Security:**
- HMAC-SHA256 signature verification with `PAYMENT_WEBHOOK_SECRET` (set in environment or config).

**Behavior:**
- `success/settlement/paid`: calls `process_payment` atomically, updates billing totals/status.
- `failed/cancelled`: records a failed `Payment` without changing billing totals.

**Responses:**
```json
{
  "success": true,
  "message": "Webhook processed",
  "data": {
    "payment": { "amount": 5000000, "status": "confirmed" },
    "billing": { "status": "paid", "remaining_amount": 0 }
  }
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

**Error Response (Amount exceeds):**
```json
{
  "success": false,
  "message": "Jumlah pembayaran melebihi sisa tagihan (Rp2.500.000)"
}
```

---

### 4.3 Get Payment Detail
```
GET /api/payment/:id
```

**Response:**
```json
{
  "id": 1,
  "billing_id": 1,
  "amount": 2500000,
  "payment_date": "2024-12-26 14:30:45",
  "payment_method": {
    "id": 1,
    "nama": "Bank Transfer"
  },
  "status": "confirmed",
  "reference_number": "BCA-20241226-001",
  "notes": "Pembayaran cicilan"
}
```

---

### 4.4 Cancel Payment
```
PUT /api/payment/:id/cancel
```

**Response:**
```json
{
  "success": true,
  "message": "Pembayaran berhasil dibatalkan"
}
```

---

### 4.5 Get Payment History for Billing
```
GET /api/payment/billing/:billing_id/history
```

**Response:**
```json
{
  "billing": {
    "id": 1,
    "mahasiswa": {
      "nim": "2024001",
      "nama": "Adi Prayogo"
    },
    "amount": 5000000,
    "status": "partial",
    "total_paid": 2500000,
    "remaining_amount": 2500000
  },
  "payments": [
    {
      "id": 1,
      "amount": 2500000,
      "payment_date": "2024-12-26 14:30:45",
      "payment_method": "Bank Transfer",
      "status": "confirmed",
      "reference_number": "BCA-20241226-001"
    }
  ]
}
```

---

## 5. ERROR HANDLING

### Common Error Responses

**404 Not Found:**
```json
{
  "description": "Not Found"
}
```

**400 Bad Request:**
```json
{
  "success": false,
  "message": "Deskripsi error spesifik"
}
```

**500 Internal Server Error:**
```json
{
  "success": false,
  "message": "Error description from server"
}
```

---

## 6. WORKFLOW EXAMPLES

### Scenario: Complete Payment Flow

**Step 1: Create Semester**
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

**Step 2: Generate Billing**
```bash
curl -X POST http://localhost:5000/api/billing/generate-active
```

**Step 3: Check Billing Status**
```bash
curl http://localhost:5000/api/billing/summary
```

**Step 4: Create Payment Method**
```bash
curl -X POST http://localhost:5000/api/payment/methods \
  -H "Content-Type: application/json" \
  -d '{
    "nama": "Bank Transfer"
  }'
```

**Step 5: Record Payment**
```bash
curl -X POST http://localhost:5000/api/payment \
  -H "Content-Type: application/json" \
  -d '{
    "billing_id": 1,
    "payment_method_id": 1,
    "amount": 5000000,
    "reference_number": "BCA-20241226-001"
  }'
```

**Step 6: Check Updated Billing**
```bash
curl http://localhost:5000/api/billing/1
```

---

## 7. USEFUL QUERIES

### Get All Unpaid Billings for a Semester
```
GET /api/billing?status=unpaid&semester_id=1
```

### Get All Partial Payments
```
GET /api/billing?status=partial
```

### Get Student Billing History
```
GET /api/billing?mahasiswa_id=1
```

### Get Overdue Billings
```
GET /api/billing/overdue
```

### Get Payment History for Specific Billing
```
GET /api/payment/billing/1/history
```

---

**Last Updated:** December 2024
**Version:** 1.0.0
