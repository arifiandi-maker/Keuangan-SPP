from flask import current_app, render_template_string
from flask_mail import Mail, Message
from typing import Dict, Any, Optional
from datetime import datetime

mail = Mail()


class EmailService:
    """
    Service untuk mengirim email notifications.
    """
    
    @staticmethod
    def init_app(app):
        """
        Initialize Flask-Mail dengan konfigurasi dari app.
        
        Args:
            app: Flask application instance
        """
        mail.init_app(app)
    
    @staticmethod
    def send_payment_receipt(payment_data: Dict[str, Any], recipient_email: str) -> Dict[str, Any]:
        """
        Kirim email receipt setelah pembayaran sukses.
        
        Args:
            payment_data: Data pembayaran {billing, payment, mahasiswa}
            recipient_email: Email tujuan
            
        Returns:
            dict: Status pengiriman email
        """
        try:
            # Extract data
            mahasiswa = payment_data.get('mahasiswa', {})
            billing = payment_data.get('billing', {})
            payment = payment_data.get('payment', {})
            
            # Email subject
            subject = f"Bukti Pembayaran SPP - {mahasiswa.get('nim', 'N/A')}"
            
            # HTML template
            html_body = EmailService._generate_receipt_html(payment_data)
            
            # Plain text fallback
            text_body = f"""
Bukti Pembayaran SPP

Mahasiswa:
- NIM: {mahasiswa.get('nim', 'N/A')}
- Nama: {mahasiswa.get('nama', 'N/A')}
- Program Studi: {mahasiswa.get('program_studi', 'N/A')}

Detail Pembayaran:
- Jumlah: Rp {payment.get('amount', 0):,.0f}
- Metode: {payment.get('method', 'N/A')}
- Tanggal: {payment.get('payment_date', 'N/A')}
- No. Referensi: {payment.get('reference_number', 'N/A')}

Status Billing:
- Total Tagihan: Rp {billing.get('amount', 0):,.0f}
- Sudah Dibayar: Rp {billing.get('total_paid', 0):,.0f}
- Sisa: Rp {billing.get('remaining_amount', 0):,.0f}
- Status: {billing.get('status', 'N/A').upper()}

Terima kasih atas pembayaran Anda.

---
Sistem Keuangan SPP
Universitas XYZ
            """
            
            # Send email
            msg = Message(
                subject=subject,
                recipients=[recipient_email],
                body=text_body,
                html=html_body,
                sender=current_app.config.get('MAIL_DEFAULT_SENDER', 'noreply@university.ac.id')
            )
            
            mail.send(msg)
            
            return {
                'success': True,
                'message': f'Email receipt berhasil dikirim ke {recipient_email}',
                'recipient': recipient_email
            }
            
        except Exception as e:
            return {
                'success': False,
                'message': f'Gagal mengirim email: {str(e)}',
                'recipient': recipient_email
            }
    
    @staticmethod
    def send_overdue_reminder(mahasiswa_data: Dict[str, Any], billings: list) -> Dict[str, Any]:
        """
        Kirim reminder untuk billing yang overdue.
        
        Args:
            mahasiswa_data: Data mahasiswa {nim, nama, email}
            billings: List billing yang overdue
            
        Returns:
            dict: Status pengiriman
        """
        try:
            email = mahasiswa_data.get('email')
            if not email:
                return {
                    'success': False,
                    'message': 'Email mahasiswa tidak tersedia'
                }
            
            subject = f"Reminder Pembayaran SPP - {mahasiswa_data.get('nim')}"
            
            html_body = EmailService._generate_reminder_html(mahasiswa_data, billings)
            
            text_body = f"""
Reminder Pembayaran SPP

Yth. {mahasiswa_data.get('nama')},
NIM: {mahasiswa_data.get('nim')}

Anda memiliki {len(billings)} tagihan yang belum dibayar:

"""
            for b in billings:
                text_body += f"""
- Semester: {b.get('semester')}
  Jumlah: Rp {b.get('remaining_amount', 0):,.0f}
  Denda: Rp {b.get('penalty_amount', 0):,.0f}
  Jatuh Tempo: {b.get('due_date')}
  Status: {b.get('status', '').upper()}
"""
            
            text_body += """
Mohon segera melakukan pembayaran untuk menghindari denda lebih lanjut.

---
Sistem Keuangan SPP
            """
            
            msg = Message(
                subject=subject,
                recipients=[email],
                body=text_body,
                html=html_body,
                sender=current_app.config.get('MAIL_DEFAULT_SENDER', 'noreply@university.ac.id')
            )
            
            mail.send(msg)
            
            return {
                'success': True,
                'message': f'Reminder berhasil dikirim ke {email}',
                'recipient': email
            }
            
        except Exception as e:
            return {
                'success': False,
                'message': f'Gagal mengirim reminder: {str(e)}'
            }
    
    @staticmethod
    def _generate_receipt_html(payment_data: Dict[str, Any]) -> str:
        """
        Generate HTML template untuk receipt.
        """
        mahasiswa = payment_data.get('mahasiswa', {})
        billing = payment_data.get('billing', {})
        payment = payment_data.get('payment', {})
        
        return f"""
<!DOCTYPE html>
<html>
<head>
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ background: #2c3e50; color: white; padding: 20px; text-align: center; }}
        .content {{ padding: 20px; background: #f9f9f9; }}
        .section {{ margin-bottom: 20px; }}
        .label {{ font-weight: bold; color: #555; }}
        .value {{ color: #2c3e50; }}
        .status {{ display: inline-block; padding: 5px 10px; border-radius: 3px; }}
        .status-paid {{ background: #27ae60; color: white; }}
        .status-partial {{ background: #f39c12; color: white; }}
        .status-unpaid {{ background: #e74c3c; color: white; }}
        .footer {{ text-align: center; padding: 20px; color: #777; font-size: 12px; }}
        table {{ width: 100%; border-collapse: collapse; }}
        td {{ padding: 8px; border-bottom: 1px solid #ddd; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🧾 Bukti Pembayaran SPP</h1>
            <p>Universitas XYZ</p>
        </div>
        
        <div class="content">
            <div class="section">
                <h3>📋 Data Mahasiswa</h3>
                <table>
                    <tr>
                        <td class="label">NIM</td>
                        <td class="value">{mahasiswa.get('nim', 'N/A')}</td>
                    </tr>
                    <tr>
                        <td class="label">Nama</td>
                        <td class="value">{mahasiswa.get('nama', 'N/A')}</td>
                    </tr>
                    <tr>
                        <td class="label">Program Studi</td>
                        <td class="value">{mahasiswa.get('program_studi', 'N/A')}</td>
                    </tr>
                </table>
            </div>
            
            <div class="section">
                <h3>💳 Detail Pembayaran</h3>
                <table>
                    <tr>
                        <td class="label">Jumlah Bayar</td>
                        <td class="value"><strong>Rp {payment.get('amount', 0):,.0f}</strong></td>
                    </tr>
                    <tr>
                        <td class="label">Metode Pembayaran</td>
                        <td class="value">{payment.get('method', 'N/A')}</td>
                    </tr>
                    <tr>
                        <td class="label">Tanggal</td>
                        <td class="value">{payment.get('payment_date', 'N/A')}</td>
                    </tr>
                    <tr>
                        <td class="label">No. Referensi</td>
                        <td class="value">{payment.get('reference_number', 'N/A')}</td>
                    </tr>
                </table>
            </div>
            
            <div class="section">
                <h3>📊 Status Billing</h3>
                <table>
                    <tr>
                        <td class="label">Total Tagihan</td>
                        <td class="value">Rp {billing.get('amount', 0):,.0f}</td>
                    </tr>
                    <tr>
                        <td class="label">Sudah Dibayar</td>
                        <td class="value">Rp {billing.get('total_paid', 0):,.0f}</td>
                    </tr>
                    <tr>
                        <td class="label">Sisa Tagihan</td>
                        <td class="value">Rp {billing.get('remaining_amount', 0):,.0f}</td>
                    </tr>
                    <tr>
                        <td class="label">Status</td>
                        <td><span class="status status-{billing.get('status', 'unpaid')}">{billing.get('status', 'N/A').upper()}</span></td>
                    </tr>
                </table>
            </div>
            
            <div class="section" style="background: #e8f5e9; padding: 15px; border-left: 4px solid #27ae60;">
                <p style="margin: 0;">✅ Pembayaran Anda telah berhasil diproses.</p>
                <p style="margin: 5px 0 0 0; font-size: 12px; color: #555;">
                    Simpan email ini sebagai bukti pembayaran.
                </p>
            </div>
        </div>
        
        <div class="footer">
            <p>Email ini dibuat otomatis oleh Sistem Keuangan SPP.</p>
            <p>Jika ada pertanyaan, hubungi bagian keuangan.</p>
            <p>&copy; {datetime.now().year} Universitas XYZ</p>
        </div>
    </div>
</body>
</html>
        """
    
    @staticmethod
    def _generate_reminder_html(mahasiswa_data: Dict[str, Any], billings: list) -> str:
        """
        Generate HTML template untuk reminder.
        """
        nim = mahasiswa_data.get('nim', 'N/A')
        nama = mahasiswa_data.get('nama', 'N/A')
        
        billings_html = ""
        total_due = 0
        
        for b in billings:
            due_amount = b.get('remaining_amount', 0) + b.get('penalty_amount', 0)
            total_due += due_amount
            
            billings_html += f"""
            <tr>
                <td>{b.get('semester', 'N/A')}</td>
                <td style="text-align: right;">Rp {b.get('remaining_amount', 0):,.0f}</td>
                <td style="text-align: right;">Rp {b.get('penalty_amount', 0):,.0f}</td>
                <td style="text-align: right;"><strong>Rp {due_amount:,.0f}</strong></td>
                <td><span class="status status-{b.get('status', 'unpaid')}">{b.get('status', '').upper()}</span></td>
            </tr>
            """
        
        return f"""
<!DOCTYPE html>
<html>
<head>
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ background: #e74c3c; color: white; padding: 20px; text-align: center; }}
        .content {{ padding: 20px; background: #f9f9f9; }}
        .alert {{ background: #fff3cd; border-left: 4px solid #ffc107; padding: 15px; margin: 20px 0; }}
        table {{ width: 100%; border-collapse: collapse; margin: 15px 0; }}
        th, td {{ padding: 10px; text-align: left; border-bottom: 1px solid #ddd; }}
        th {{ background: #f0f0f0; font-weight: bold; }}
        .status {{ display: inline-block; padding: 5px 10px; border-radius: 3px; font-size: 11px; }}
        .status-unpaid {{ background: #e74c3c; color: white; }}
        .status-partial {{ background: #f39c12; color: white; }}
        .total-row {{ background: #ffe6e6; font-weight: bold; }}
        .footer {{ text-align: center; padding: 20px; color: #777; font-size: 12px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>⚠️ Reminder Pembayaran SPP</h1>
            <p>Universitas XYZ</p>
        </div>
        
        <div class="content">
            <p>Yth. <strong>{nama}</strong>,<br>
            NIM: <strong>{nim}</strong></p>
            
            <div class="alert">
                <strong>⚠️ Perhatian!</strong><br>
                Anda memiliki <strong>{len(billings)}</strong> tagihan yang belum dibayar.
                Mohon segera melakukan pembayaran untuk menghindari denda lebih lanjut.
            </div>
            
            <h3>📋 Detail Tunggakan</h3>
            <table>
                <thead>
                    <tr>
                        <th>Semester</th>
                        <th style="text-align: right;">Sisa Tagihan</th>
                        <th style="text-align: right;">Denda</th>
                        <th style="text-align: right;">Total</th>
                        <th>Status</th>
                    </tr>
                </thead>
                <tbody>
                    {billings_html}
                    <tr class="total-row">
                        <td colspan="3" style="text-align: right;">TOTAL YANG HARUS DIBAYAR:</td>
                        <td style="text-align: right;">Rp {total_due:,.0f}</td>
                        <td></td>
                    </tr>
                </tbody>
            </table>
            
            <div style="background: #e8f5e9; padding: 15px; border-left: 4px solid #27ae60; margin-top: 20px;">
                <h4 style="margin-top: 0;">💡 Cara Pembayaran:</h4>
                <ol style="margin: 10px 0;">
                    <li>Transfer ke rekening universitas</li>
                    <li>Konfirmasi pembayaran melalui sistem</li>
                    <li>Simpan bukti pembayaran</li>
                </ol>
                <p style="margin-bottom: 0; font-size: 12px;">
                    Untuk informasi lebih lanjut, hubungi bagian keuangan.
                </p>
            </div>
        </div>
        
        <div class="footer">
            <p>Email ini dibuat otomatis oleh Sistem Keuangan SPP.</p>
            <p>&copy; {datetime.now().year} Universitas XYZ</p>
        </div>
    </div>
</body>
</html>
        """
