"""
Analytics Service untuk Payment Analysis & Insights
"""
import csv
import json
from datetime import datetime, timedelta
from collections import defaultdict
from decimal import Decimal
from models import db, Payment, Billing, Mahasiswa, PaymentMethod
from sqlalchemy import func


class AnalyticsService:
    """
    Service untuk analisis data pembayaran dan generate insights.
    """

    @staticmethod
    def import_payment_data_from_csv(file_path):
        """
        Import payment data dari CSV file.
        Expected columns: nim, jumlah, tanggal, status
        
        Args:
            file_path: Path ke CSV file
            
        Returns:
            dict: Import result dengan created_count, skipped_count, errors
        """
        created_count = 0
        skipped_count = 0
        errors = []

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                
                for idx, row in enumerate(reader, start=2):  # Start from 2 (header is row 1)
                    try:
                        # Parse input
                        nim = row.get('nim', '').strip()
                        jumlah = int(row.get('jumlah', 0))
                        tanggal_str = row.get('tanggal', '').strip()
                        status = row.get('status', 'confirmed').strip()

                        if not nim or not jumlah or not tanggal_str:
                            errors.append(f"Row {idx}: Missing required fields (nim, jumlah, tanggal)")
                            continue

                        # Parse tanggal (expected format: YYYY-MM-DD)
                        try:
                            tanggal = datetime.strptime(tanggal_str, '%Y-%m-%d')
                        except ValueError:
                            errors.append(f"Row {idx}: Invalid date format '{tanggal_str}' (expected YYYY-MM-DD)")
                            continue

                        # Find mahasiswa
                        mahasiswa = Mahasiswa.query.filter_by(nim=nim).first()
                        if not mahasiswa:
                            errors.append(f"Row {idx}: Mahasiswa dengan NIM {nim} tidak ditemukan")
                            continue

                        # Find billing (latest unpaid/partial for this student)
                        billing = Billing.query.filter_by(
                            mahasiswa_id=mahasiswa.id
                        ).filter(Billing.status.in_(['unpaid', 'partial'])).first()

                        if not billing:
                            errors.append(f"Row {idx}: Tidak ada billing aktif untuk {nim}")
                            skipped_count += 1
                            continue

                        # Use default payment method if not specified
                        payment_method = PaymentMethod.query.filter_by(nama='Bank Transfer').first()
                        if not payment_method:
                            payment_method = PaymentMethod.query.first()

                        # Create payment
                        payment = Payment(
                            billing_id=billing.id,
                            payment_method_id=payment_method.id,
                            amount=jumlah,
                            status=status,
                            payment_date=tanggal,
                            reference_number=f"CSV-{nim}-{tanggal_str}"
                        )
                        db.session.add(payment)
                        created_count += 1

                    except Exception as e:
                        errors.append(f"Row {idx}: {str(e)}")

                db.session.commit()

        except FileNotFoundError:
            return {
                'success': False,
                'message': f'File tidak ditemukan: {file_path}',
                'created_count': 0,
                'errors': []
            }
        except Exception as e:
            db.session.rollback()
            return {
                'success': False,
                'message': f'Error import CSV: {str(e)}',
                'created_count': 0,
                'errors': errors
            }

        return {
            'success': True,
            'message': f'Import berhasil: {created_count} payment dibuat',
            'created_count': created_count,
            'skipped_count': skipped_count,
            'errors': errors if errors else None
        }

    @staticmethod
    def get_monthly_analytics(month=None, year=None):
        """
        Generate analytics untuk bulan tertentu.
        
        Args:
            month: Bulan (1-12), default bulan sekarang
            year: Tahun, default tahun sekarang
            
        Returns:
            dict: Analytics data untuk dashboard
        """
        if month is None:
            month = datetime.now().month
        if year is None:
            year = datetime.now().year

        # Date range untuk bulan
        start_date = datetime(year, month, 1)
        if month == 12:
            end_date = datetime(year + 1, 1, 1)
        else:
            end_date = datetime(year, month + 1, 1)

        # Query payments untuk bulan ini
        payments_this_month = Payment.query.filter(
            Payment.payment_date >= start_date,
            Payment.payment_date < end_date,
            Payment.status == 'confirmed'
        ).all()

        # Total revenue
        total_revenue = sum(p.amount for p in payments_this_month)

        # Mahasiswa yang sudah bayar bulan ini
        paying_students_this_month = len(set(p.billing.mahasiswa_id for p in payments_this_month))

        # Total mahasiswa aktif
        active_students = Mahasiswa.query.filter_by(status='aktif').count()

        # Collection rate
        collection_rate = (paying_students_this_month / active_students * 100) if active_students > 0 else 0

        # Billing stats
        all_billings = Billing.query.all()
        total_billings = len(all_billings)
        paid_billings = len([b for b in all_billings if b.status == 'paid'])
        partial_billings = len([b for b in all_billings if b.status == 'partial'])
        unpaid_billings = len([b for b in all_billings if b.status == 'unpaid'])

        # Total outstanding
        total_outstanding = sum(b.remaining_amount for b in all_billings if b.remaining_amount > 0)

        return {
            'period': f'{year}-{month:02d}',
            'revenue': {
                'total_revenue_month': total_revenue,
                'total_outstanding': total_outstanding
            },
            'collection': {
                'collection_rate': round(collection_rate, 2),
                'students_paid_this_month': paying_students_this_month,
                'total_active_students': active_students,
                'payments_count': len(payments_this_month)
            },
            'billing_status': {
                'total_billings': total_billings,
                'paid': paid_billings,
                'partial': partial_billings,
                'unpaid': unpaid_billings,
                'paid_percentage': round((paid_billings / total_billings * 100) if total_billings > 0 else 0, 2)
            }
        }

    @staticmethod
    def get_top_debtors(limit=10):
        """
        Ambil top N mahasiswa dengan tunggakan terbesar.
        
        Args:
            limit: Jumlah top debtors (default 10)
            
        Returns:
            list: Top debtors dengan detail
        """
        billings = Billing.query.filter(Billing.remaining_amount > 0).all()

        debtors = []
        for billing in billings:
            days_overdue = (datetime.now().date() - billing.due_date).days if billing.due_date < datetime.now().date() else 0
            
            debtors.append({
                'ranking': 0,
                'nim': billing.mahasiswa.nim,
                'nama': billing.mahasiswa.nama,
                'program_studi': billing.mahasiswa.program_studi,
                'tunggakan': billing.remaining_amount,
                'total_billing': billing.amount,
                'sudah_bayar': billing.total_paid,
                'due_date': billing.due_date.strftime('%Y-%m-%d'),
                'days_overdue': max(days_overdue, 0),
                'status': 'OVERDUE' if days_overdue > 0 else 'NOT DUE YET'
            })

        # Sort by tunggakan (descending)
        debtors.sort(key=lambda x: x['tunggakan'], reverse=True)

        # Add ranking
        for idx, debtor in enumerate(debtors[:limit], start=1):
            debtor['ranking'] = idx

        return debtors[:limit]

    @staticmethod
    def get_overdue_debtors_by_period(months=2):
        """
        Ambil mahasiswa dengan tunggakan lebih dari N bulan.
        
        Args:
            months: Jumlah bulan (default 2)
            
        Returns:
            dict: Rekomendasi dengan detail
        """
        cutoff_date = datetime.now().date() - timedelta(days=months * 30)

        overdue_billings = Billing.query.filter(
            Billing.due_date < cutoff_date,
            Billing.status.in_(['unpaid', 'partial']),
            Billing.remaining_amount > 0
        ).all()

        recommendation_list = []
        total_overdue_amount = 0

        for billing in overdue_billings:
            days_overdue = (datetime.now().date() - billing.due_date).days
            
            recommendation_list.append({
                'nim': billing.mahasiswa.nim,
                'nama': billing.mahasiswa.nama,
                'email': f"mahasiswa_{billing.mahasiswa.nim}@university.ac.id",  # Placeholder
                'phone': '0812-XXXX-XXXX',  # Placeholder
                'tunggakan': billing.remaining_amount,
                'due_date': billing.due_date.strftime('%Y-%m-%d'),
                'days_overdue': days_overdue,
                'program_studi': billing.mahasiswa.program_studi
            })
            total_overdue_amount += billing.remaining_amount

        # Sort by days_overdue (descending)
        recommendation_list.sort(key=lambda x: x['days_overdue'], reverse=True)

        return {
            'recommendation': f'Kirim reminder ke {len(recommendation_list)} mahasiswa dengan tunggakan >{months} bulan',
            'mahasiswa_count': len(recommendation_list),
            'total_overdue_amount': total_overdue_amount,
            'period_months': months,
            'mahasiswa_list': recommendation_list
        }

    @staticmethod
    def get_payment_trend(months=6):
        """
        Ambil trend pembayaran untuk N bulan terakhir.
        
        Args:
            months: Jumlah bulan ke belakang
            
        Returns:
            dict: Trend data
        """
        trend_data = []

        for i in range(months, 0, -1):
            target_date = datetime.now() - timedelta(days=i * 30)
            month_num = target_date.month
            year_num = target_date.year

            # Count payments
            start_date = datetime(year_num, month_num, 1)
            if month_num == 12:
                end_date = datetime(year_num + 1, 1, 1)
            else:
                end_date = datetime(year_num, month_num + 1, 1)

            payments = Payment.query.filter(
                Payment.payment_date >= start_date,
                Payment.payment_date < end_date,
                Payment.status == 'confirmed'
            ).all()

            total_revenue = sum(p.amount for p in payments)
            payment_count = len(payments)

            trend_data.append({
                'period': f'{year_num}-{month_num:02d}',
                'revenue': total_revenue,
                'payment_count': payment_count,
                'average_payment': int(total_revenue / payment_count) if payment_count > 0 else 0
            })

        return {
            'trend_months': months,
            'data': trend_data
        }

    @staticmethod
    def get_comprehensive_report():
        """
        Generate comprehensive report untuk dashboard.
        Combines all analytics dalam satu JSON response.
        
        Returns:
            dict: Complete analytics report
        """
        now = datetime.now()

        return {
            'generated_at': now.isoformat(),
            'monthly_analytics': AnalyticsService.get_monthly_analytics(now.month, now.year),
            'top_debtors': AnalyticsService.get_top_debtors(limit=10),
            'overdue_recommendation': AnalyticsService.get_overdue_debtors_by_period(months=2),
            'payment_trend': AnalyticsService.get_payment_trend(months=6),
            'summary': {
                'message': 'Data analytics siap untuk dashboard frontend',
                'total_reports_sections': 4
            }
        }

    @staticmethod
    def export_report_to_json(file_path):
        """
        Export comprehensive report ke JSON file.
        
        Args:
            file_path: Path untuk save JSON file
            
        Returns:
            dict: Success status
        """
        try:
            report = AnalyticsService.get_comprehensive_report()
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2, ensure_ascii=False, default=str)
            
            return {
                'success': True,
                'message': f'Report exported ke {file_path}',
                'file_size': len(json.dumps(report))
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'Error export report: {str(e)}'
            }
