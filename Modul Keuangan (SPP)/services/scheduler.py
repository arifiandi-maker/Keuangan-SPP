from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class SchedulerManager:
    """
    Manager untuk APScheduler - mengelola scheduled jobs
    """
    
    scheduler = None
    
    @staticmethod
    def init_scheduler(app):
        """
        Inisialisasi scheduler.
        
        Args:
            app: Flask app instance
        """
        if SchedulerManager.scheduler is None:
            SchedulerManager.scheduler = BackgroundScheduler()
            
            # Konfigurasi dari app config
            if app.config.get('SCHEDULER_API_ENABLED'):
                SchedulerManager.scheduler.configure(
                    timezone=app.config.get('SCHEDULER_TIMEZONE', 'UTC')
                )
        
        return SchedulerManager.scheduler
    
    @staticmethod
    def add_billing_job(app):
        """
        Tambahkan job untuk generate billing otomatis.
        
        Job ini akan dijalankan di awal bulan ganjil (Januari, Maret, Mei, Juli, Agustus, September, November)
        untuk semester gasal, dan awal bulan genap (Februari, April, Juni, Oktober, Desember) untuk semester genap.
        
        Atau bisa dikonfigurasi berdasarkan kebutuhan institusi.
        
        Args:
            app: Flask app instance
        """
        from services.billing_service import BillingService
        
        scheduler = SchedulerManager.init_scheduler(app)
        
        # Job: Generate billing untuk semester aktif
        # Jalankan setiap hari Senin jam 01:00 (atau bisa dikustomisasi)
        # Untuk production, bisa diganti dengan tanggal spesifik semester
        
        try:
            scheduler.add_job(
                func=SchedulerManager._generate_billing_job,
                trigger=CronTrigger(day_of_week='0', hour=1, minute=0),  # Minggu jam 01:00
                id='generate_billing_job',
                name='Generate Billing untuk Semester Aktif',
                replace_existing=True,
                args=[app]
            )
            logger.info('✅ Job "generate_billing_job" berhasil ditambahkan')
        except Exception as e:
            logger.error(f'❌ Error menambahkan job: {str(e)}')
    
    @staticmethod
    def add_billing_job_specific_date(app, day, month, hour=1, minute=0):
        """
        Tambahkan job untuk generate billing pada tanggal spesifik setiap tahunnya.
        
        Args:
            app: Flask app instance
            day: Tanggal (1-31)
            month: Bulan (1-12)
            hour: Jam (0-23)
            minute: Menit (0-59)
        """
        from services.billing_service import BillingService
        
        scheduler = SchedulerManager.init_scheduler(app)
        
        try:
            scheduler.add_job(
                func=SchedulerManager._generate_billing_job,
                trigger=CronTrigger(month=month, day=day, hour=hour, minute=minute),
                id=f'generate_billing_job_{month}_{day}',
                name=f'Generate Billing - {day}/{month} {hour:02d}:{minute:02d}',
                replace_existing=True,
                args=[app]
            )
            logger.info(f'✅ Job generate billing untuk {day}/{month} {hour:02d}:{minute:02d} ditambahkan')
        except Exception as e:
            logger.error(f'❌ Error menambahkan job: {str(e)}')
    
    @staticmethod
    def add_multiple_semester_jobs(app, semester_dates):
        """
        Tambahkan multiple jobs untuk multiple semesters.
        
        Args:
            app: Flask app instance
            semester_dates: List of dicts dengan format:
                [
                    {'month': 1, 'day': 15, 'semester_id': 1},  # Semester 1 start
                    {'month': 8, 'day': 1, 'semester_id': 2},   # Semester 2 start
                ]
        """
        for date_config in semester_dates:
            month = date_config.get('month')
            day = date_config.get('day')
            
            SchedulerManager.add_billing_job_specific_date(app, day, month)
    
    @staticmethod
    def _generate_billing_job(app):
        """
        Function yang dipanggil oleh scheduler untuk generate billing.
        
        Args:
            app: Flask app instance
        """
        from services.billing_service import BillingService
        
        with app.app_context():
            try:
                result = BillingService.generate_billing_for_active_semester()
                
                if result['success']:
                    logger.info(f"✅ Billing generation successful: {result['message']}")
                    logger.info(f"   Created: {result['created_count']}, Skipped: {result['skipped_count']}")
                else:
                    logger.warning(f"⚠️  Billing generation warning: {result['message']}")
                    
            except Exception as e:
                logger.error(f'❌ Error generating billing: {str(e)}', exc_info=True)
    
    @staticmethod
    def start_scheduler():
        """
        Start scheduler.
        """
        if SchedulerManager.scheduler and not SchedulerManager.scheduler.running:
            SchedulerManager.scheduler.start()
            logger.info('✅ Scheduler started')
    
    @staticmethod
    def stop_scheduler():
        """
        Stop scheduler.
        """
        if SchedulerManager.scheduler and SchedulerManager.scheduler.running:
            SchedulerManager.scheduler.shutdown()
            logger.info('✅ Scheduler stopped')
    
    @staticmethod
    def get_jobs():
        """
        Ambil daftar semua jobs yang terdaftar.
        
        Returns:
            list: Daftar jobs
        """
        if SchedulerManager.scheduler:
            return SchedulerManager.scheduler.get_jobs()
        return []
    
    @staticmethod
    def print_jobs():
        """
        Print semua jobs yang terdaftar.
        """
        jobs = SchedulerManager.get_jobs()
        if jobs:
            logger.info('📋 Registered Jobs:')
            for job in jobs:
                logger.info(f'   - {job.id}: {job.name} | Next run: {job.next_run_time}')
        else:
            logger.info('📋 No jobs registered')
