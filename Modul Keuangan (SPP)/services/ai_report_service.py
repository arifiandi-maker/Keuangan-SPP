from typing import Dict, Any, Optional
import json
from datetime import datetime, timedelta
from flask import current_app
from openai import OpenAI

from models import db, Billing, Payment, Mahasiswa, Semester
from services.analytics_service import AnalyticsService


class AIReportService:
    """
    AI-powered financial report generation menggunakan OpenAI API.
    Generate natural language insights dari data analytics.
    """
    
    @staticmethod
    def _get_client() -> OpenAI:
        """
        Get OpenAI client dengan API key dari config.
        """
        api_key = current_app.config.get('OPENAI_API_KEY')
        if not api_key:
            raise ValueError(
                "OPENAI_API_KEY tidak ditemukan. "
                "Set OPENAI_API_KEY di .env atau environment variables."
            )
        return OpenAI(api_key=api_key)
    
    @staticmethod
    def generate_financial_report(
        month: Optional[int] = None, 
        year: Optional[int] = None,
        include_recommendations: bool = True
    ) -> Dict[str, Any]:
        """
        Generate AI-powered financial report dengan natural language insights.
        
        Args:
            month: Bulan untuk analisis (default: bulan saat ini)
            year: Tahun untuk analisis (default: tahun saat ini)
            include_recommendations: Include AI recommendations
            
        Returns:
            dict: AI-generated financial report
        """
        try:
            # Ambil data analytics
            analytics = AnalyticsService.get_comprehensive_report()
            
            # Prepare context untuk AI
            context = AIReportService._prepare_analytics_context(analytics)
            
            # Generate AI insights
            client = AIReportService._get_client()
            model = current_app.config.get('OPENAI_MODEL', 'gpt-4-turbo-preview')
            
            prompt = AIReportService._build_prompt(context, include_recommendations)
            
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Anda adalah financial analyst ahli untuk sistem pembayaran SPP universitas. "
                            "Tugas Anda adalah menganalisis data keuangan dan memberikan insights yang actionable. "
                            "Gunakan bahasa Indonesia yang profesional namun mudah dipahami. "
                            "Fokus pada: collection rate, revenue trends, overdue payments, dan recommendations."
                        )
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.7,
                max_tokens=2000
            )
            
            ai_insights = response.choices[0].message.content
            
            return {
                'success': True,
                'generated_at': datetime.now().isoformat(),
                'model': model,
                'report': {
                    'raw_data': analytics,
                    'ai_insights': ai_insights,
                    'summary': AIReportService._extract_summary(ai_insights)
                },
                'usage': {
                    'prompt_tokens': response.usage.prompt_tokens,
                    'completion_tokens': response.usage.completion_tokens,
                    'total_tokens': response.usage.total_tokens
                }
            }
            
        except Exception as e:
            return {
                'success': False,
                'message': f'Gagal generate AI report: {str(e)}',
                'error_type': type(e).__name__
            }
    
    @staticmethod
    def generate_collection_strategy(target_collection_rate: float = 90.0) -> Dict[str, Any]:
        """
        Generate AI-powered collection strategy untuk meningkatkan collection rate.
        
        Args:
            target_collection_rate: Target collection rate yang diinginkan (%)
            
        Returns:
            dict: AI-generated collection strategy
        """
        try:
            # Ambil data
            analytics = AnalyticsService.get_comprehensive_report()
            current_rate = analytics['monthly_analytics']['collection']['collection_rate']
            
            # Prepare context
            context = {
                'current_collection_rate': current_rate,
                'target_collection_rate': target_collection_rate,
                'gap': target_collection_rate - current_rate,
                'overdue_count': analytics['overdue_recommendation']['mahasiswa_count'],
                'total_overdue_amount': analytics['overdue_recommendation']['total_overdue_amount'],
                'top_debtors': analytics['top_debtors']['debtors'][:5]
            }
            
            client = AIReportService._get_client()
            model = current_app.config.get('OPENAI_MODEL', 'gpt-4-turbo-preview')
            
            prompt = f"""
Sebagai financial strategist, buatlah strategi collection yang komprehensif berdasarkan data berikut:

SITUASI SAAT INI:
- Collection Rate: {current_rate}%
- Target Collection Rate: {target_collection_rate}%
- Gap: {context['gap']:.1f}%
- Jumlah Mahasiswa Overdue: {context['overdue_count']} mahasiswa
- Total Tunggakan: Rp {context['total_overdue_amount']:,.0f}

TOP 5 DEBTORS:
{json.dumps(context['top_debtors'], indent=2, default=str)}

INSTRUKSI:
1. Analisis situasi dan identifikasi masalah utama
2. Buat strategi konkret untuk mencapai target (prioritas, timeline, actions)
3. Rekomendasi teknologi/tools yang bisa membantu
4. Metrics untuk tracking progress
5. Risk mitigation

Format output dalam struktur markdown yang rapi.
"""
            
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Anda adalah financial strategist ahli dengan spesialisasi collection management. "
                            "Berikan strategi yang actionable, realistic, dan terukur."
                        )
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.8,
                max_tokens=2500
            )
            
            strategy = response.choices[0].message.content
            
            return {
                'success': True,
                'generated_at': datetime.now().isoformat(),
                'context': context,
                'strategy': strategy,
                'usage': {
                    'prompt_tokens': response.usage.prompt_tokens,
                    'completion_tokens': response.usage.completion_tokens,
                    'total_tokens': response.usage.total_tokens
                }
            }
            
        except Exception as e:
            return {
                'success': False,
                'message': f'Gagal generate collection strategy: {str(e)}',
                'error_type': type(e).__name__
            }
    
    @staticmethod
    def analyze_payment_pattern(mahasiswa_id: int) -> Dict[str, Any]:
        """
        Analisis payment pattern mahasiswa tertentu menggunakan AI.
        
        Args:
            mahasiswa_id: ID mahasiswa
            
        Returns:
            dict: AI analysis of payment behavior
        """
        try:
            mahasiswa = Mahasiswa.query.get(mahasiswa_id)
            if not mahasiswa:
                raise ValueError(f"Mahasiswa dengan ID {mahasiswa_id} tidak ditemukan")
            
            # Ambil history billing
            billings = Billing.query.filter_by(mahasiswa_id=mahasiswa_id).all()
            
            # Prepare data
            payment_history = []
            for billing in billings:
                payments = [{
                    'amount': p.amount,
                    'date': p.payment_date.strftime('%Y-%m-%d'),
                    'method': p.payment_method.nama,
                    'status': p.status
                } for p in billing.payments]
                
                payment_history.append({
                    'semester': f"{billing.semester.tahun_akademik} - S{billing.semester.semester_number}",
                    'amount': billing.amount,
                    'status': billing.status,
                    'due_date': billing.due_date.strftime('%Y-%m-%d'),
                    'total_paid': billing.total_paid,
                    'remaining': billing.remaining_amount,
                    'penalty': billing.penalty_amount or 0,
                    'payments': payments
                })
            
            context = {
                'mahasiswa': {
                    'nim': mahasiswa.nim,
                    'nama': mahasiswa.nama,
                    'program_studi': mahasiswa.program_studi,
                    'status': mahasiswa.status
                },
                'payment_history': payment_history
            }
            
            client = AIReportService._get_client()
            model = current_app.config.get('OPENAI_MODEL', 'gpt-4-turbo-preview')
            
            prompt = f"""
Analisis payment behavior mahasiswa berikut:

PROFIL:
- NIM: {context['mahasiswa']['nim']}
- Nama: {context['mahasiswa']['nama']}
- Program Studi: {context['mahasiswa']['program_studi']}

PAYMENT HISTORY:
{json.dumps(context['payment_history'], indent=2)}

INSTRUKSI:
1. Identifikasi payment pattern (on-time, late, atau inconsistent)
2. Analisis metode pembayaran yang digunakan
3. Prediksi risk level untuk pembayaran selanjutnya (low/medium/high)
4. Rekomendasi pendekatan collection yang sesuai
5. Saran komunikasi yang efektif

Format output dalam struktur yang mudah dibaca.
"""
            
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Anda adalah behavior analyst yang ahli dalam menganalisis payment patterns. "
                            "Berikan analisis yang objektif dan actionable."
                        )
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.7,
                max_tokens=1500
            )
            
            analysis = response.choices[0].message.content
            
            return {
                'success': True,
                'generated_at': datetime.now().isoformat(),
                'mahasiswa': context['mahasiswa'],
                'analysis': analysis,
                'usage': {
                    'prompt_tokens': response.usage.prompt_tokens,
                    'completion_tokens': response.usage.completion_tokens,
                    'total_tokens': response.usage.total_tokens
                }
            }
            
        except Exception as e:
            return {
                'success': False,
                'message': f'Gagal analyze payment pattern: {str(e)}',
                'error_type': type(e).__name__
            }
    
    @staticmethod
    def _prepare_analytics_context(analytics: Dict[str, Any]) -> Dict[str, Any]:
        """
        Prepare analytics data untuk AI context.
        """
        return {
            'monthly': analytics['monthly_analytics'],
            'top_debtors': analytics['top_debtors'][:10] if isinstance(analytics['top_debtors'], list) else [],
            'overdue': analytics['overdue_recommendation'],
            'trend': analytics['payment_trend']['data'][-6:] if analytics['payment_trend'].get('data') else []
        }
    
    @staticmethod
    def _build_prompt(context: Dict[str, Any], include_recommendations: bool) -> str:
        """
        Build prompt untuk AI.
        """
        monthly = context['monthly']
        
        # Get values with defaults for missing fields
        revenue_month = monthly.get('revenue', {}).get('total_revenue_month', 0)
        outstanding = monthly.get('revenue', {}).get('total_outstanding', 0)
        collection_rate = monthly.get('collection', {}).get('collection_rate', 0)
        students_paid = monthly.get('collection', {}).get('students_paid_this_month', 0)
        total_students = monthly.get('collection', {}).get('total_active_students', 0)
        payments_count = monthly.get('collection', {}).get('payments_count', 0)
        
        billing = monthly.get('billing_status', {})
        total_billings = billing.get('total_billings', 0)
        paid = billing.get('paid', 0)
        paid_pct = billing.get('paid_percentage', 0)
        partial = billing.get('partial', 0)
        unpaid = billing.get('unpaid', 0)
        
        overdue_count = context.get('overdue', {}).get('mahasiswa_count', 0)
        overdue_amount = context.get('overdue', {}).get('total_overdue_amount', 0)
        
        prompt = f"""
Analisis data keuangan pembayaran SPP berikut dan berikan insights yang actionable:

=== REVENUE & COLLECTION ===
- Total Revenue Bulan Ini: Rp {revenue_month:,.0f}
- Total Outstanding: Rp {outstanding:,.0f}
- Collection Rate: {collection_rate:.1f}%
- Mahasiswa yang Sudah Bayar: {students_paid} dari {total_students} mahasiswa
- Total Pembayaran: {payments_count} transaksi

=== BILLING STATUS ===
- Total Billing: {total_billings}
- Paid: {paid} ({paid_pct:.1f}%)
- Partial: {partial}
- Unpaid: {unpaid}

=== OVERDUE SITUATION ===
- Mahasiswa Overdue >2 bulan: {overdue_count} mahasiswa
- Total Tunggakan Overdue: Rp {overdue_amount:,.0f}

=== TOP 5 DEBTORS ===
{json.dumps(context.get('top_debtors', [])[:5], indent=2, default=str)}

=== PAYMENT TREND (Last 6 Months) ===
{json.dumps(context.get('trend', []), indent=2, default=str)}

INSTRUKSI:
1. Berikan executive summary (2-3 kalimat)
2. Analisis collection rate - apakah bagus/cukup/kurang? Bandingkan dengan standar industri (target: 85-95%)
3. Identifikasi masalah utama dari data
4. Analisis trend pembayaran - apakah meningkat/menurun/stabil?
"""
        
        if include_recommendations:
            prompt += """
5. Berikan 3-5 rekomendasi konkret untuk meningkatkan collection
6. Prioritas action items (high/medium/low priority)
"""
        
        prompt += """
Format output dalam markdown yang rapi dengan sections dan bullet points.
Gunakan emoji untuk visual clarity (📊 📈 📉 ⚠️ ✅ ❌ 💡).
"""
        
        return prompt
    
    @staticmethod
    def _extract_summary(ai_insights: str) -> Dict[str, Any]:
        """
        Extract summary dari AI insights untuk quick view.
        """
        lines = ai_insights.split('\n')
        first_paragraph = []
        
        for line in lines[:10]:
            if line.strip():
                first_paragraph.append(line.strip())
                if len(first_paragraph) >= 3:
                    break
        
        return {
            'preview': ' '.join(first_paragraph)[:200] + '...' if first_paragraph else 'AI insights generated',
            'length': len(ai_insights),
            'has_recommendations': 'rekomendasi' in ai_insights.lower()
        }
