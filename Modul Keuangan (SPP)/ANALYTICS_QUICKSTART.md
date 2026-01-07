# Analytics Quick Start Guide

## Scenario: Monthly Payment Analysis & Dashboard

### Step 1: Import Payment Data dari CSV

**CSV Format:**
```csv
nim,jumlah,tanggal,status
2024001,2500000,2025-01-15,confirmed
2024002,5000000,2025-01-16,confirmed
2024003,3000000,2025-01-17,confirmed
```

**Via CLI:**
```bash
python cli.py analytics-import sample_payments.csv
```

**Via API (cURL):**
```bash
curl -X POST -F "file=@sample_payments.csv" \
  http://localhost:5000/api/analytics/import-csv
```

**Via API (Python):**
```python
import requests

files = {'file': open('sample_payments.csv', 'rb')}
response = requests.post(
    'http://localhost:5000/api/analytics/import-csv',
    files=files
)
print(response.json())
```

---

## Step 2: Generate Report

### Option A: Via CLI (Console)
```bash
python cli.py analytics-report
```

Output:
```
📈 Generating comprehensive analytics report...

📊 ANALYTICS REPORT
============================================================

💰 MONTHLY REVENUE (2025-01)
   Total Revenue: Rp 18,500,000.00
   Outstanding: Rp 11,500,000.00

📊 COLLECTION RATE
   Rate: 80.0%
   Students Paid: 4/5

...
```

### Option B: Via API (JSON for Dashboard)
```bash
# Get comprehensive report (all sections)
curl http://localhost:5000/api/analytics/comprehensive
```

Response:
```json
{
  "success": true,
  "data": {
    "generated_at": "2025-01-04T10:30:45.123456",
    "monthly_analytics": {
      "period": "2025-01",
      "revenue": {
        "total_revenue_month": 18500000,
        "total_outstanding": 11500000
      },
      "collection": {
        "collection_rate": 80.0,
        "students_paid_this_month": 4,
        "total_active_students": 5
      }
    },
    "top_debtors": [
      {
        "ranking": 1,
        "nim": "2024003",
        "nama": "Citra",
        "tunggakan": 5000000,
        "status": "NOT DUE YET"
      }
    ],
    "overdue_recommendation": {
      "recommendation": "Kirim reminder ke 2 mahasiswa dengan tunggakan >2 bulan",
      "mahasiswa_count": 2,
      "total_overdue_amount": 8000000
    },
    "payment_trend": {
      "trend_months": 6,
      "data": [ ... ]
    }
  }
}
```

### Option C: Via Python
```python
from app import create_app
from services.analytics_service import AnalyticsService

app = create_app('development')

with app.app_context():
    report = AnalyticsService.get_comprehensive_report()
    print(report)
```

---

## Step 3: Get Specific Insights

### A. Monthly Revenue & Collection Rate
```bash
curl http://localhost:5000/api/analytics/monthly?month=1&year=2025
```

**Key Metrics:**
```json
{
  "revenue": {
    "total_revenue_month": 18500000,
    "total_outstanding": 11500000
  },
  "collection": {
    "collection_rate": 80.0,
    "students_paid_this_month": 4,
    "total_active_students": 5
  }
}
```

**Interpretation:**
- Collected 80% dari total students
- Rp 18.5M masuk bulan ini
- Masih ada tunggakan Rp 11.5M

---

### B. Top 10 Debtors
```bash
curl http://localhost:5000/api/analytics/top-debtors?limit=10
```

**Output:**
```json
{
  "debtors": [
    {
      "ranking": 1,
      "nim": "2024003",
      "nama": "Citra",
      "tunggakan": 5000000,
      "due_date": "2025-01-29",
      "days_overdue": 0,
      "status": "NOT DUE YET"
    },
    {
      "ranking": 2,
      "nim": "2024005",
      "nama": "Eka",
      "tunggakan": 5000000,
      "due_date": "2024-11-15",
      "days_overdue": 51,
      "status": "OVERDUE"
    }
  ]
}
```

**Action Items:**
- Citra: Kirim reminder 1 minggu sebelum due date
- Eka: URGENT - sudah 51 hari overdue!

---

### C. Overdue Students (>2 months)
```bash
curl http://localhost:5000/api/analytics/overdue-recommendation?months=2
```

**Output:**
```json
{
  "recommendation": "Kirim reminder ke 2 mahasiswa dengan tunggakan >2 bulan",
  "mahasiswa_count": 2,
  "total_overdue_amount": 8000000,
  "mahasiswa_list": [
    {
      "nim": "2024005",
      "nama": "Eka",
      "tunggakan": 5000000,
      "days_overdue": 51,
      "email": "mahasiswa_2024005@university.ac.id"
    }
  ]
}
```

**Action:**
- Send SMS/email reminder ke 2 mahasiswa
- Total target collection: Rp 8M

---

### D. Payment Trend (Last 6 Months)
```bash
curl http://localhost:5000/api/analytics/payment-trend?months=6
```

**Output:**
```json
{
  "data": [
    {
      "period": "2024-08",
      "revenue": 12500000,
      "payment_count": 3,
      "average_payment": 4166667
    },
    {
      "period": "2024-09",
      "revenue": 15000000,
      "payment_count": 4,
      "average_payment": 3750000
    }
  ]
}
```

**Use Case:**
- Trend analysis untuk forecasting
- Identify peak payment months
- Resource planning

---

## Step 4: Export Reports

### Export to JSON
```bash
curl -X POST http://localhost:5000/api/analytics/export-json \
  -H "Content-Type: application/json" \
  -d '{"file_path": "my_report.json"}'
```

### Export Debtors to CSV
```bash
curl http://localhost:5000/api/analytics/export-csv > debtors.csv
```

### CLI Export
```bash
python cli.py analytics-export
# Creates: analytics_report.json
```

---

## Frontend Dashboard Integration

### Example: Vue.js Component

```vue
<template>
  <div class="analytics-dashboard">
    <!-- Summary Cards -->
    <div class="summary-row">
      <div class="card">
        <h3>Total Revenue</h3>
        <p class="amount">Rp {{ formatCurrency(analytics.monthly_analytics.revenue.total_revenue_month) }}</p>
      </div>
      <div class="card">
        <h3>Collection Rate</h3>
        <p class="rate">{{ analytics.monthly_analytics.collection.collection_rate }}%</p>
      </div>
      <div class="card">
        <h3>Outstanding</h3>
        <p class="amount">Rp {{ formatCurrency(analytics.monthly_analytics.revenue.total_outstanding) }}</p>
      </div>
    </div>

    <!-- Top Debtors Table -->
    <div class="section">
      <h2>Top 10 Debtors</h2>
      <table>
        <thead>
          <tr>
            <th>Rank</th>
            <th>NIM</th>
            <th>Nama</th>
            <th>Tunggakan</th>
            <th>Status</th>
            <th>Action</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="debtor in analytics.top_debtors" :key="debtor.nim">
            <td>{{ debtor.ranking }}</td>
            <td>{{ debtor.nim }}</td>
            <td>{{ debtor.nama }}</td>
            <td>Rp {{ formatCurrency(debtor.tunggakan) }}</td>
            <td :class="`status-${debtor.status.toLowerCase()}`">{{ debtor.status }}</td>
            <td>
              <button @click="sendReminder(debtor.nim)">Kirim Reminder</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Recommendations -->
    <div class="section recommendation">
      <h2>⚠️  Recommendations</h2>
      <p>{{ analytics.overdue_recommendation.recommendation }}</p>
      <p>Total Amount to Collect: <strong>Rp {{ formatCurrency(analytics.overdue_recommendation.total_overdue_amount) }}</strong></p>
      <button @click="sendBulkReminder()">Send Reminders to All</button>
    </div>

    <!-- Payment Trend Chart -->
    <div class="section">
      <h2>Payment Trend (6 Months)</h2>
      <canvas id="trendChart"></canvas>
    </div>
  </div>
</template>

<script>
import { Chart } from 'chart.js';

export default {
  data() {
    return {
      analytics: null,
      loading: true
    };
  },

  methods: {
    formatCurrency(value) {
      return new Intl.NumberFormat('id-ID', {
        style: 'currency',
        currency: 'IDR'
      }).format(value);
    },

    async fetchAnalytics() {
      try {
        const response = await fetch('/api/analytics/comprehensive');
        const { data } = await response.json();
        this.analytics = data;
        this.drawChart();
      } catch (error) {
        console.error('Error fetching analytics:', error);
      } finally {
        this.loading = false;
      }
    },

    drawChart() {
      const trendData = this.analytics.payment_trend.data;
      const ctx = document.getElementById('trendChart');
      
      new Chart(ctx, {
        type: 'bar',
        data: {
          labels: trendData.map(d => d.period),
          datasets: [{
            label: 'Revenue',
            data: trendData.map(d => d.revenue),
            backgroundColor: 'rgba(75, 192, 192, 0.2)',
            borderColor: 'rgba(75, 192, 192, 1)',
            borderWidth: 1
          }]
        }
      });
    },

    async sendReminder(nim) {
      // Implement reminder sending logic
      alert(`Reminder sent to ${nim}`);
    },

    async sendBulkReminder() {
      const students = this.analytics.overdue_recommendation.mahasiswa_list;
      alert(`Reminders sent to ${students.length} students`);
    }
  },

  mounted() {
    this.fetchAnalytics();
    // Refresh every 5 minutes
    setInterval(() => this.fetchAnalytics(), 5 * 60 * 1000);
  }
};
</script>

<style scoped>
.analytics-dashboard {
  padding: 20px;
}

.summary-row {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
  margin-bottom: 30px;
}

.card {
  background: white;
  padding: 20px;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
}

.card h3 {
  margin: 0;
  color: #666;
  font-size: 14px;
}

.card .amount {
  font-size: 24px;
  font-weight: bold;
  color: #2c3e50;
  margin: 10px 0 0 0;
}

table {
  width: 100%;
  border-collapse: collapse;
  margin-top: 15px;
}

th {
  background: #f5f5f5;
  padding: 12px;
  text-align: left;
}

td {
  padding: 12px;
  border-bottom: 1px solid #eee;
}

.status-overdue {
  color: #e74c3c;
  font-weight: bold;
}

.status-not-due-yet {
  color: #f39c12;
}

.recommendation {
  background: #fff3cd;
  border-left: 4px solid #ffc107;
  padding: 20px;
  margin: 20px 0;
}
</style>
```

---

## Real-World Use Cases

### Case 1: Weekly Payment Monitoring
```bash
# Every Friday, run:
python cli.py analytics-report > weekly_report.txt

# Manual review of output
# Action: Send reminder emails to overdue students
```

### Case 2: Monthly Dashboard Refresh
```bash
# 1st of every month:
curl http://localhost:5000/api/analytics/comprehensive \
  > /var/www/dashboard/data/analytics.json

# Frontend automatically refreshes with new data
```

### Case 3: Batch CSV Import
```bash
# Received payments from bank:
# 1. Convert bank report to CSV format
# 2. Import via API or CLI
python cli.py analytics-import bank_payments_jan2025.csv

# 3. Check report
python cli.py analytics-report
```

---

## Performance Tips

1. **Caching:** Cache comprehensive report for 1 hour
2. **Pagination:** Use limit parameter for large debtor lists
3. **Batch Import:** Process large CSVs in chunks
4. **Database Index:** Consider indexing payment_date for trend queries

---

## Troubleshooting

**Q: CSV import failed with "File tidak ditemukan"**
- A: Check file path is correct and file exists

**Q: Collection rate is 0%**
- A: Ensure payment records exist with status='confirmed'

**Q: Top debtors list is empty**
- A: Check if billing records exist with remaining_amount > 0

---

## Summary

Analytics system provides:
✅ CSV import untuk batch payment data
✅ Real-time metrics (revenue, collection rate)
✅ Actionable insights (top debtors, overdue warnings)
✅ Historical trends untuk forecasting
✅ Multiple export formats (JSON, CSV)
✅ API & CLI interfaces

Perfect untuk decision-making dan operational efficiency!
