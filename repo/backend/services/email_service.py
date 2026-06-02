import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
import os
from typing import List, Optional
from ..config import settings


class EmailService:
    def __init__(self):
        self.smtp_host = settings.SMTP_HOST
        self.smtp_port = settings.SMTP_PORT
        self.smtp_user = settings.SMTP_USER
        self.smtp_password = settings.SMTP_PASSWORD
        self.smtp_from = settings.SMTP_FROM or settings.SMTP_USER

    def send_email(
        self,
        to_emails: List[str],
        subject: str,
        body: str,
        attachments: Optional[List[str]] = None,
        is_html: bool = False
    ) -> bool:
        if not all([self.smtp_host, self.smtp_user, self.smtp_password]):
            print("SMTP configuration incomplete, skipping email send")
            print(f"Would send email to: {to_emails}")
            print(f"Subject: {subject}")
            return False

        try:
            msg = MIMEMultipart()
            msg['From'] = self.smtp_from
            msg['To'] = ', '.join(to_emails)
            msg['Subject'] = subject

            body_content = MIMEText(body, 'html' if is_html else 'plain', 'utf-8')
            msg.attach(body_content)

            if attachments:
                for filepath in attachments:
                    if os.path.exists(filepath):
                        part = MIMEBase('application', 'octet-stream')
                        with open(filepath, 'rb') as f:
                            part.set_payload(f.read())
                        encoders.encode_base64(part)
                        filename = os.path.basename(filepath)
                        part.add_header(
                            'Content-Disposition',
                            f'attachment; filename="{filename}"'
                        )
                        msg.attach(part)

            server = smtplib.SMTP(self.smtp_host, self.smtp_port)
            server.starttls()
            server.login(self.smtp_user, self.smtp_password)
            text = msg.as_string()
            server.sendmail(self.smtp_from, to_emails, text)
            server.quit()

            print(f"Email sent successfully to {to_emails}")
            return True

        except Exception as e:
            print(f"Failed to send email: {e}")
            return False

    def send_live_report_email(
        self,
        to_emails: List[str],
        live_topic: str,
        summary_data: dict,
        report_filepath: Optional[str] = None
    ) -> bool:
        subject = f"【直播复盘报告】{live_topic}"

        key_metrics = summary_data.get('key_metrics', {})
        highlights = summary_data.get('highlights', [])
        problems = summary_data.get('problems', [])

        body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <h2 style="color: #2c3e50;">直播复盘报告 - {live_topic}</h2>

            <h3 style="color: #3498db;">📊 核心数据指标</h3>
            <table style="border-collapse: collapse; width: 100%; margin-bottom: 20px;">
                <tr>
                    <td style="padding: 8px; border: 1px solid #ddd;"><strong>总观看人数</strong></td>
                    <td style="padding: 8px; border: 1px solid #ddd;">{key_metrics.get('total_viewers', '-')}</td>
                </tr>
                <tr>
                    <td style="padding: 8px; border: 1px solid #ddd;"><strong>峰值在线</strong></td>
                    <td style="padding: 8px; border: 1px solid #ddd;">{key_metrics.get('peak_online', '-')}</td>
                </tr>
                <tr>
                    <td style="padding: 8px; border: 1px solid #ddd;"><strong>总订单量</strong></td>
                    <td style="padding: 8px; border: 1px solid #ddd;">{key_metrics.get('total_orders', '-')}</td>
                </tr>
                <tr>
                    <td style="padding: 8px; border: 1px solid #ddd;"><strong>转化率</strong></td>
                    <td style="padding: 8px; border: 1px solid #ddd;">{key_metrics.get('conversion_rate', '-')}%</td>
                </tr>
                <tr>
                    <td style="padding: 8px; border: 1px solid #ddd;"><strong>GMV</strong></td>
                    <td style="padding: 8px; border: 1px solid #ddd;">¥{key_metrics.get('gmv', '-'):,}</td>
                </tr>
            </table>

            <h3 style="color: #27ae60;">✨ 直播亮点</h3>
            <ul>
                {''.join([f'<li>{h}</li>' for h in highlights[:5]])}
            </ul>

            <h3 style="color: #e74c3c;">⚠️ 待改进点</h3>
            <ul>
                {''.join([f'<li>{p}</li>' for p in problems[:5]])}
            </ul>

            <p style="margin-top: 30px; padding: 15px; background: #f8f9fa; border-radius: 5px;">
                💡 详细分析报告请查看附件，包含高转化话术拆解、脚本优化建议等内容。
            </p>

            <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
            <p style="color: #888; font-size: 12px;">
                本邮件由直播复盘系统自动发送，如有问题请联系技术团队。
            </p>
        </body>
        </html>
        """

        attachments = [report_filepath] if report_filepath else None
        return self.send_email(to_emails, subject, body, attachments, is_html=True)
