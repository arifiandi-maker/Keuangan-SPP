# PROJECT STRUCTURE

```
Modul Keuangan (SPP)/
├── app.py                          # Flask application entry point
├── config.py                       # Configuration settings
├── models.py                       # Database models
├── cli.py                          # CLI commands for management
├── requirements.txt                # Python dependencies
├── .env                            # Environment variables
│
├── services/                       # Business logic layer
│   ├── __init__.py
│   ├── billing_service.py          # Billing generation & management
│   └── scheduler.py                # APScheduler configuration
│
├── routes/                         # API endpoints
│   ├── __init__.py
│   ├── billing_routes.py           # /api/billing endpoints
│   ├── semester_routes.py          # /api/semester endpoints
│   └── payment_routes.py           # /api/payment endpoints
│
├── tests/                          # Unit tests (optional)
│   ├── __init__.py
│   └── test_billing.py             # Billing service tests
│
├── docs/                           # Documentation
│   ├── README.md                   # Main documentation
│   ├── API_DOCUMENTATION.md        # API reference
│   └── SCHEDULER_CONFIG_EXAMPLES.py # Scheduler setup examples
│
├── spp.db                          # SQLite database (auto-created)
│
└── scheduler_config_examples.py    # Example scheduler configurations
```

## FILE DESCRIPTIONS

### Core Files

#### `app.py`
- Flask application factory
- Database initialization
- Blueprint registration
- Scheduler setup
- Run on: `python app.py`

#### `config.py`
- Configuration classes (Development, Production)
- Database settings
- Scheduler settings
- Load from environment variables

#### `models.py`
- SQLAlchemy ORM models:
  - `Mahasiswa` - Student records
  - `Semester` - Academic semester
  - `Billing` - Student billing records
  - `Payment` - Payment transactions
  - `PaymentMethod` - Payment methods

#### `cli.py`
- Command-line interface
- Database seeding
- Manual billing generation
- Reporting commands
- Usage: `python cli.py <command>`

### Business Logic

#### `services/billing_service.py`
- `BillingService` class with static methods:
  - `generate_billing_for_semester()` - Generate billing for semester
  - `generate_billing_for_active_semester()` - Auto-generate for active semester
  - `update_billing_status()` - Update payment status
  - `get_student_billing()` - Retrieve student billings
  - `get_overdue_billings()` - Find overdue payments
  - `get_billing_summary()` - Statistics

#### `services/scheduler.py`
- `SchedulerManager` class:
  - `init_scheduler()` - Initialize APScheduler
  - `add_billing_job()` - Add default job
  - `add_billing_job_specific_date()` - Add custom date job
  - `add_multiple_semester_jobs()` - Batch add jobs
  - `start_scheduler()` / `stop_scheduler()` - Control scheduler
  - `get_jobs()` / `print_jobs()` - Monitor jobs

### API Routes

#### `routes/billing_routes.py`
```
POST   /api/billing/generate/<semester_id>
POST   /api/billing/generate-active
GET    /api/billing
GET    /api/billing/<id>
GET    /api/billing/summary
GET    /api/billing/overdue
```

#### `routes/semester_routes.py`
```
GET    /api/semester
POST   /api/semester
GET    /api/semester/<id>
PUT    /api/semester/<id>/activate
DELETE /api/semester/<id>
```

#### `routes/payment_routes.py`
```
GET    /api/payment/methods
POST   /api/payment/methods
GET    /api/payment
POST   /api/payment
GET    /api/payment/<id>
PUT    /api/payment/<id>/cancel
GET    /api/payment/billing/<id>/history
```

### CLI Commands

```
python cli.py seed                          # Seed database
python cli.py generate-billing              # Generate for active semester
python cli.py generate-billing --sem <id>   # Generate for specific semester
python cli.py show-billing                  # Show all billings
python cli.py show-overdue                  # Show overdue billings
python cli.py show-summary                  # Show billing summary
python cli.py scheduler-status              # Show scheduled jobs
```

## DEPENDENCIES

**requirements.txt:**
- Flask==2.3.0
- Flask-SQLAlchemy==3.0.0
- Flask-Migrate==4.0.0
- APScheduler==3.10.0
- python-dotenv==1.0.0

## KEY FEATURES

✅ **Automatic Billing Generation**
- Triggered by scheduler at configured times
- Creates billing for all active students
- Amount based on program_studi
- Due date: 14 days after semester start

✅ **Payment Management**
- Record payments with multiple methods
- Automatic status updates
- Payment history tracking
- Overdue detection

✅ **Scheduled Jobs (APScheduler)**
- Configurable triggers (cron expressions)
- Multiple job support
- Error handling & logging
- Job monitoring

✅ **RESTful API**
- Comprehensive endpoints
- Query filtering
- Error responses
- JSON format

✅ **CLI Interface**
- Database management
- Manual operations
- Reporting
- Configuration

✅ **Testing**
- Unit tests included
- Test fixtures
- Service testing

## GETTING STARTED

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Seed database:**
   ```bash
   python cli.py seed
   ```

3. **Run application:**
   ```bash
   python app.py
   ```

4. **Generate billing:**
   ```bash
   curl -X POST http://localhost:5000/api/billing/generate-active
   ```

5. **View scheduler status:**
   ```bash
   python cli.py scheduler-status
   ```

## CUSTOMIZATION

### Change Billing Rates
Edit `services/billing_service.py`:
```python
BILLING_RATES = {
    'Teknik': 5_000_000,
    'Ekonomi': 4_000_000,
    # Add more programs here
}
```

### Change Scheduler Triggers
Edit `app.py` or use `scheduler_config_examples.py`:
```python
# Example: Generate every January 15 at 02:00
SchedulerManager.add_billing_job_specific_date(app, day=15, month=1, hour=2, minute=0)
```

### Change Database
Edit `.env`:
```
DATABASE_URL=postgresql://user:password@localhost/spp_db
```

## MONITORING

Check scheduled jobs:
```bash
python cli.py scheduler-status
```

View overdue payments:
```bash
curl http://localhost:5000/api/billing/overdue
```

Get summary:
```bash
curl http://localhost:5000/api/billing/summary
```

## TROUBLESHOOTING

**No jobs running?**
```bash
python cli.py scheduler-status
```

**Database issues?**
```bash
python cli.py seed  # Reset database
```

**Missing data?**
Check if students have `status='aktif'` in database.

---

**Version:** 1.0.0  
**Last Updated:** December 2024  
**Author:** AI Assistant for Sistem SPP
