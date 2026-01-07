"""
Contoh-contoh konfigurasi scheduler untuk berbagai skenario.
"""

from services.scheduler import SchedulerManager


# =====================================================
# SKENARIO 1: Gasal & Genap pada tanggal tertentu
# =====================================================
def setup_semester_jobs_scenario1(app):
    """
    Scenario: 
    - Semester Gasal dimulai 15 Januari → Generate Billing 15 Januari jam 02:00
    - Semester Genap dimulai 1 Agustus → Generate Billing 1 Agustus jam 02:00
    """
    # Semester Gasal (January)
    SchedulerManager.add_billing_job_specific_date(
        app,
        day=15,
        month=1,
        hour=2,
        minute=0
    )
    
    # Semester Genap (August)
    SchedulerManager.add_billing_job_specific_date(
        app,
        day=1,
        month=8,
        hour=2,
        minute=0
    )


# =====================================================
# SKENARIO 2: Setiap Minggu (untuk testing)
# =====================================================
def setup_weekly_job(app):
    """
    Scenario: Generate billing setiap Minggu jam 01:00
    Cocok untuk testing atau billing dengan jadwal flexible.
    """
    SchedulerManager.add_billing_job(app)  # Default: Minggu jam 01:00


# =====================================================
# SKENARIO 3: Multiple semesters dengan konfigurasi bulk
# =====================================================
def setup_multiple_semester_jobs(app):
    """
    Scenario: Setup multiple semesters sekaligus dengan data dictionary.
    """
    semester_dates = [
        # Semester Gasal - 15 Januari jam 02:00
        {
            'month': 1,
            'day': 15,
            'hour': 2,
            'minute': 0,
            'semester_id': 1
        },
        # Semester Genap - 1 Agustus jam 02:00
        {
            'month': 8,
            'day': 1,
            'hour': 2,
            'minute': 0,
            'semester_id': 2
        },
    ]
    
    for config in semester_dates:
        SchedulerManager.add_billing_job_specific_date(
            app,
            day=config['day'],
            month=config['month'],
            hour=config.get('hour', 1),
            minute=config.get('minute', 0)
        )


# =====================================================
# SKENARIO 4: Setiap awal bulan (flexibility maksimal)
# =====================================================
def setup_monthly_job(app):
    """
    Scenario: Generate billing setiap awal bulan (1st) jam 02:00
    Berguna jika institusi punya custom semester schedule.
    """
    from apscheduler.triggers.cron import CronTrigger
    from services.scheduler import SchedulerManager
    
    scheduler = SchedulerManager.init_scheduler(app)
    
    scheduler.add_job(
        func=SchedulerManager._generate_billing_job,
        trigger=CronTrigger(day=1, hour=2, minute=0),  # Every 1st of month
        id='monthly_billing_job',
        name='Generate Billing - Monthly (1st)',
        replace_existing=True,
        args=[app]
    )


# =====================================================
# SKENARIO 5: Custom - Specific dates per semester
# =====================================================
def setup_custom_dates(app):
    """
    Scenario: Setup dengan tanggal custom yang berbeda tiap tahun.
    """
    # Year 2024
    SchedulerManager.add_billing_job_specific_date(app, day=20, month=1, hour=1, minute=0)
    SchedulerManager.add_billing_job_specific_date(app, day=10, month=8, hour=1, minute=0)
    
    # Untuk year 2025+, bisa tambah:
    # SchedulerManager.add_billing_job_specific_date(app, day=20, month=1, hour=1, minute=0)
    # SchedulerManager.add_billing_job_specific_date(app, day=10, month=8, hour=1, minute=0)


# =====================================================
# SKENARIO 6: Testing - Multiple schedule dalam sehari
# =====================================================
def setup_testing_jobs(app):
    """
    Scenario: Setup jobs untuk testing dengan interval pendek.
    CATATAN: Jangan gunakan di production!
    """
    from apscheduler.triggers.cron import CronTrigger
    from services.scheduler import SchedulerManager
    import logging
    
    scheduler = SchedulerManager.init_scheduler(app)
    logger = logging.getLogger(__name__)
    
    # Job setiap jam (untuk testing)
    scheduler.add_job(
        func=SchedulerManager._generate_billing_job,
        trigger=CronTrigger(minute=0),  # Setiap jam
        id='hourly_billing_test',
        name='Test Job - Hourly',
        replace_existing=True,
        args=[app]
    )
    
    logger.info("⚠️  Testing jobs enabled - JANGAN GUNAKAN DI PRODUCTION!")


# =====================================================
# SKENARIO 7: Production-ready dengan error handling
# =====================================================
def setup_production_jobs(app):
    """
    Scenario: Setup untuk production dengan best practices.
    """
    from datetime import datetime
    import logging
    
    logger = logging.getLogger(__name__)
    
    # Log startup
    logger.info(f"🚀 Starting scheduler setup at {datetime.now()}")
    
    try:
        # Setup basic semester jobs
        setup_semester_jobs_scenario1(app)
        
        # Log jobs
        SchedulerManager.print_jobs()
        
        logger.info("✅ Scheduler setup completed successfully")
        
    except Exception as e:
        logger.error(f"❌ Error setting up scheduler: {str(e)}", exc_info=True)
        raise


# =====================================================
# USAGE EXAMPLES
# =====================================================

"""
Gunakan salah satu setup function di dalam app.py:

# Option 1: Simple (Semester Gasal & Genap)
if __name__ == '__main__':
    app = create_app('development')
    setup_semester_jobs_scenario1(app)
    app.run(debug=True)

# Option 2: Production
if __name__ == '__main__':
    app = create_app('production')
    setup_production_jobs(app)
    app.run(debug=False)

# Option 3: Testing
if __name__ == '__main__':
    app = create_app('development')
    setup_testing_jobs(app)
    app.run(debug=True)

# Lihat status jobs:
python cli.py scheduler-status
"""
