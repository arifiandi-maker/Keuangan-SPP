#!/usr/bin/env python
"""
CLI commands untuk manage billing system.
"""

import sys
from datetime import datetime, timedelta
from app import create_app, db
from models import Mahasiswa, Semester, PaymentMethod, Billing
from services.billing_service import BillingService
from services.scheduler import SchedulerManager
from services.analytics_service import AnalyticsService
from services.ai_report_service import AIReportService

app = create_app('development')


def seed_data():
    """
    Seed database dengan data dummy untuk testing.
    """
    with app.app_context():
        print("🌱 Seeding database...")
        
        # Clear existing data
        db.drop_all()
        db.create_all()
        
        # Create payment methods
        print("  ➕ Creating payment methods...")
        methods = [
            PaymentMethod(nama='Bank Transfer', deskripsi='Transfer melalui ATM atau Mobile Banking'),
            PaymentMethod(nama='E-Wallet', deskripsi='Pembayaran melalui e-wallet'),
            PaymentMethod(nama='Tunai', deskripsi='Pembayaran tunai di kasir'),
        ]
        for method in methods:
            db.session.add(method)
        
        # Create semesters
        print("  ➕ Creating semesters...")
        today = datetime.now().date()
        semester1_start = datetime(2024, 1, 15).date()
        semester1_end = datetime(2024, 6, 30).date()
        semester2_start = datetime(2024, 8, 1).date()
        semester2_end = datetime(2024, 12, 30).date()
        
        semesters = [
            Semester(
                semester_number=1,
                tahun_akademik='2024/2025',
                start_date=semester1_start,
                end_date=semester1_end,
                is_active=True
            ),
            Semester(
                semester_number=2,
                tahun_akademik='2024/2025',
                start_date=semester2_start,
                end_date=semester2_end,
                is_active=False
            ),
        ]
        for semester in semesters:
            db.session.add(semester)
        
        # Create mahasiswa
        print("  ➕ Creating mahasiswa...")
        students = [
            # Teknik Informatika
            Mahasiswa(nim='2024001', nama='Adi Prayogo', program_studi='Teknik', tahun_masuk=2024, status='aktif'),
            Mahasiswa(nim='2024002', nama='Budi Santoso', program_studi='Teknik', tahun_masuk=2024, status='aktif'),
            Mahasiswa(nim='2024003', nama='Citra Dewi', program_studi='Teknik', tahun_masuk=2024, status='aktif'),
            Mahasiswa(nim='2023001', nama='Doni Setiawan', program_studi='Teknik', tahun_masuk=2023, status='aktif'),
            
            # Ekonomi
            Mahasiswa(nim='2024010', nama='Eka Putri', program_studi='Ekonomi', tahun_masuk=2024, status='aktif'),
            Mahasiswa(nim='2024011', nama='Fajar Rahman', program_studi='Ekonomi', tahun_masuk=2024, status='aktif'),
            Mahasiswa(nim='2024012', nama='Gina Wulandari', program_studi='Ekonomi', tahun_masuk=2024, status='aktif'),
            Mahasiswa(nim='2023010', nama='Hardi Wijaya', program_studi='Ekonomi', tahun_masuk=2023, status='aktif'),
            
            # Non-aktif
            Mahasiswa(nim='2022001', nama='Indra Kusuma', program_studi='Teknik', tahun_masuk=2022, status='lulus'),
            Mahasiswa(nim='2022010', nama='Joko Rahmat', program_studi='Ekonomi', tahun_masuk=2022, status='non-aktif'),
        ]
        for student in students:
            db.session.add(student)
        
        db.session.commit()
        print("✅ Database seeding completed!\n")
        
        # Print summary
        print("📊 Data Summary:")
        print(f"  Mahasiswa: {Mahasiswa.query.count()}")
        print(f"  Semesters: {Semester.query.count()}")
        print(f"  Payment Methods: {PaymentMethod.query.count()}\n")


def generate_billing(semester_id=None):
    """
    Generate billing untuk semester tertentu atau semester aktif.
    
    Usage:
        python cli.py generate-billing
        python cli.py generate-billing --semester 1
    """
    with app.app_context():
        if semester_id:
            result = BillingService.generate_billing_for_semester(semester_id)
        else:
            result = BillingService.generate_billing_for_active_semester()
        
        if result['success']:
            print(f"✅ {result['message']}")
            print(f"   Created: {result['created_count']}")
            if result['skipped_count']:
                print(f"   Skipped: {result['skipped_count']}")
            print(f"   Due Date: {result['due_date']}")
        else:
            print(f"❌ {result['message']}")


def show_billings():
    """
    Tampilkan semua billing.
    """
    with app.app_context():
        billings = Billing.query.all()
        
        if not billings:
            print("Tidak ada billing")
            return
        
        print("\n📋 Daftar Billing:\n")
        print(f"{'ID':<5} {'NIM':<10} {'Nama':<20} {'Program':<10} {'Amount':<15} {'Status':<10} {'Due Date':<12}")
        print("-" * 90)
        
        for b in billings:
            print(f"{b.id:<5} {b.mahasiswa.nim:<10} {b.mahasiswa.nama:<20} {b.program_studi:<10} Rp{b.amount:>13,} {b.status:<10} {b.due_date}")


def show_overdue():
    """
    Tampilkan billing yang overdue.
    """
    with app.app_context():
        overdue = BillingService.get_overdue_billings()
        
        if not overdue:
            print("✅ Tidak ada billing yang overdue")
            return
        
        print("\n⚠️  Daftar Billing Overdue:\n")
        print(f"{'ID':<5} {'NIM':<10} {'Nama':<20} {'Amount':<15} {'Overdue (hari)':<15}")
        print("-" * 70)
        
        today = datetime.now().date()
        for b in overdue:
            days = (today - b.due_date).days
            print(f"{b.id:<5} {b.mahasiswa.nim:<10} {b.mahasiswa.nama:<20} Rp{b.amount:>13,} {days:<15}")


def show_summary():
    """
    Tampilkan summary billing.
    """
    with app.app_context():
        summary = BillingService.get_billing_summary()
        
        print("\n📊 Ringkasan Billing:\n")
        print(f"Total Billing: {summary['total_billings']}")
        print(f"Total Amount: Rp{summary['total_amount']:,}")
        print(f"Total Paid: Rp{summary['total_paid']:,}")
        print(f"Total Unpaid: Rp{summary['total_unpaid']:,}")
        print(f"Percentage Paid: {summary['percentage_paid']:.1f}%")
        print(f"Paid Count: {summary['paid_count']}")
        print(f"Unpaid Count: {summary['unpaid_count']}\n")


def scheduler_status():
    """
    Tampilkan status scheduler.
    """
    with app.app_context():
        print("\n🕐 Scheduler Status:\n")
        SchedulerManager.print_jobs()
        print()


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("""
Usage: python cli.py <command> [options]

Commands:
  seed                    Seed database dengan data dummy
  generate-billing        Generate billing untuk semester aktif
  generate-billing --sem <id>   Generate billing untuk semester tertentu
  show-billing            Tampilkan semua billing
  show-overdue            Tampilkan billing yang overdue
  show-summary            Tampilkan summary billing
  scheduler-status        Tampilkan status scheduler

Examples:
  python cli.py seed
  python cli.py generate-billing
  python cli.py generate-billing --sem 1
  python cli.py show-billing
        """)
        sys.exit(0)
    
    command = sys.argv[1]
    
    try:
        if command == 'seed':
            seed_data()
        elif command == 'generate-billing':
            semester_id = None
            if len(sys.argv) > 3 and sys.argv[2] == '--sem':
                semester_id = int(sys.argv[3])
            generate_billing(semester_id)
        elif command == 'show-billing':
            show_billings()
        elif command == 'show-overdue':
            show_overdue()
        elif command == 'show-summary':
            show_summary()
        elif command == 'scheduler-status':
            scheduler_status()
        elif command.startswith('analytics-import'):
            # analytics-import path/to/file.csv
            parts = command.split()
            if len(parts) < 2:
                print("❌ Usage: analytics-import <file_path>")
                sys.exit(1)
            analytics_import_csv(parts[1])
        elif command == 'analytics-report':
            analytics_generate_report()
        elif command == 'analytics-export':
            analytics_export_json()
        elif command == 'ai-report':
            ai_financial_report()
        elif command == 'ai-strategy':
            ai_collection_strategy()
        elif command == 'ai-analyze-student':
            ai_analyze_student()
        else:
            print(f"❌ Unknown command: {command}")
            sys.exit(1)
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

def analytics_import_csv(file_path):
    """
    Import payment data dari CSV file.
    """
    with app.app_context():
        print(f"📊 Importing payment data dari {file_path}...")
        result = AnalyticsService.import_payment_data_from_csv(file_path)
        
        if result['success']:
            print(f"✅ {result['message']}")
            print(f"   Created: {result['created_count']}")
            print(f"   Skipped: {result['skipped_count']}")
            if result.get('errors'):
                print(f"   Errors: {len(result['errors'])}")
                for error in result['errors'][:5]:
                    print(f"     - {error}")
        else:
            print(f"❌ {result['message']}")
            sys.exit(1)


def ai_financial_report():
    """
    Generate AI-powered financial report.
    """
    with app.app_context():
        print("\n🤖 GENERATING AI FINANCIAL REPORT...")
        print("=" * 60)
        
        result = AIReportService.generate_financial_report(include_recommendations=True)
        
        if result['success']:
            print(f"\n✅ Report Generated Successfully")
            print(f"   Model: {result['model']}")
            print(f"   Tokens Used: {result['usage']['total_tokens']}")
            print(f"\n{'=' * 60}")
            print(result['report']['ai_insights'])
            print(f"{'=' * 60}\n")
        else:
            print(f"\n❌ Error: {result['message']}")


def ai_collection_strategy():
    """
    Generate AI-powered collection strategy.
    """
    target_rate = float(sys.argv[2]) if len(sys.argv) > 2 else 90.0
    
    with app.app_context():
        print(f"\n🎯 GENERATING COLLECTION STRATEGY (Target: {target_rate}%)...")
        print("=" * 60)
        
        result = AIReportService.generate_collection_strategy(target_collection_rate=target_rate)
        
        if result['success']:
            print(f"\n✅ Strategy Generated Successfully")
            print(f"   Current Rate: {result['context']['current_collection_rate']:.1f}%")
            print(f"   Target Rate: {result['context']['target_collection_rate']:.1f}%")
            print(f"   Gap: {result['context']['gap']:.1f}%")
            print(f"   Tokens Used: {result['usage']['total_tokens']}")
            print(f"\n{'=' * 60}")
            print(result['strategy'])
            print(f"{'=' * 60}\n")
        else:
            print(f"\n❌ Error: {result['message']}")


def ai_analyze_student():
    """
    Analyze payment pattern mahasiswa tertentu.
    """
    if len(sys.argv) < 3:
        print("❌ Error: Mahasiswa ID required")
        print("Usage: python cli.py ai-analyze-student <mahasiswa_id>")
        return
    
    mahasiswa_id = int(sys.argv[2])
    
    with app.app_context():
        print(f"\n🔍 ANALYZING PAYMENT PATTERN (Mahasiswa ID: {mahasiswa_id})...")
        print("=" * 60)
        
        result = AIReportService.analyze_payment_pattern(mahasiswa_id)
        
        if result['success']:
            print(f"\n✅ Analysis Complete")
            print(f"   NIM: {result['mahasiswa']['nim']}")
            print(f"   Nama: {result['mahasiswa']['nama']}")
            print(f"   Tokens Used: {result['usage']['total_tokens']}")
            print(f"\n{'=' * 60}")
            print(result['analysis'])
            print(f"{'=' * 60}\n")
        else:
            print(f"\n❌ Error: {result['message']}")


def analytics_generate_report():
    """
    Generate comprehensive analytics report.
    """
    with app.app_context():
        print("📈 Generating comprehensive analytics report...")
        
        report = AnalyticsService.get_comprehensive_report()
        
        # Print summary
        print("\n📊 ANALYTICS REPORT")
        print("=" * 60)
        
        monthly = report.get('monthly_analytics', {})
        print(f"\n💰 MONTHLY REVENUE ({monthly.get('period')})")
        print(f"   Total Revenue: Rp {monthly.get('revenue', {}).get('total_revenue_month', 0):,.0f}")
        print(f"   Outstanding: Rp {monthly.get('revenue', {}).get('total_outstanding', 0):,.0f}")
        
        collection = monthly.get('collection', {})
        print(f"\n📊 COLLECTION RATE")
        print(f"   Rate: {collection.get('collection_rate', 0)}%")
        print(f"   Students Paid: {collection.get('students_paid_this_month', 0)}/{collection.get('total_active_students', 0)}")
        
        billing = monthly.get('billing_status', {})
        print(f"\n📋 BILLING STATUS")
        print(f"   Total: {billing.get('total_billings', 0)}")
        print(f"   Paid: {billing.get('paid', 0)} ({billing.get('paid_percentage', 0)}%)")
        print(f"   Partial: {billing.get('partial', 0)}")
        print(f"   Unpaid: {billing.get('unpaid', 0)}")
        
        debtors = report.get('top_debtors', [])
        if debtors:
            print(f"\n👥 TOP 10 DEBTORS")
            for debtor in debtors[:5]:
                print(f"   {debtor['ranking']}. {debtor['nama']} ({debtor['nim']})")
                print(f"      Tunggakan: Rp {debtor['tunggakan']:,.0f}")
                print(f"      Status: {debtor['status']}")
        
        recommendation = report.get('overdue_recommendation', {})
        print(f"\n⚠️  RECOMMENDATION")
        print(f"   {recommendation.get('recommendation')}")
        print(f"   Total Amount: Rp {recommendation.get('total_overdue_amount', 0):,.0f}")
        
        print("\n" + "=" * 60)
        print("✅ Report generated successfully!")


def analytics_export_json():
    """
    Export comprehensive report ke JSON file.
    """
    with app.app_context():
        file_path = 'analytics_report.json'
        print(f"💾 Exporting report ke {file_path}...")
        
        result = AnalyticsService.export_report_to_json(file_path)
        
        if result['success']:
            print(f"✅ {result['message']}")
        else:
            print(f"❌ {result['message']}")
            sys.exit(1)