import os
import uuid
import base64
from pathlib import Path
from html import escape as html_escape
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from .models import Notification, EmailLog, CertificateTemplate, WebsiteBranding, SiteSetting
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib import colors
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from io import BytesIO
from django.core.files.base import ContentFile


def find_dropin_assets_logo():
    """
    Phase 9: Checks `/assets/logo.*` at the repository root (`<repo>/assets/logo.{png,svg,webp,jpg,jpeg}`).
    Returns Path if found, else None.
    """
    repo_root = Path(settings.BASE_DIR).parent
    assets_dir = repo_root / 'assets'
    if not assets_dir.exists():
        return None
    for ext in ('png', 'svg', 'webp', 'jpg', 'jpeg'):
        candidate = assets_dir / f'logo.{ext}'
        if candidate.is_file():
            return candidate
    return None


def resolve_portal_branding():
    """
    Phase 9: Resolves the active portal site name, logo URL/data URI, and local raster path
    for Header, Login, Favicon, HTML Emails, and Certificate PDFs.
    Priority:
      1. Admin-configured WebsiteBranding / SiteSetting (when customized away from default)
      2. Drop-in file `/assets/logo.*`
      3. Built-in placeholder `/beat-logo.png`
    """
    branding = WebsiteBranding.objects.first()
    site_setting = SiteSetting.objects.filter(key='site_logo').first()

    site_name = (
        (branding.site_name if branding and branding.site_name else None)
        or (site_setting.site_name if site_setting and site_setting.site_name else None)
        or 'Beat Internship Portal'
    )
    logo_val = (
        (branding.primary_logo if branding and branding.primary_logo else None)
        or (site_setting.logo if site_setting and site_setting.logo else None)
        or '/beat-logo.png'
    )

    # Check if drop-in /assets/logo.* exists and logo is still on default placeholder
    dropin = find_dropin_assets_logo()
    if dropin and logo_val in ('', '/beat-logo.png'):
        ext = dropin.suffix.lower().lstrip('.')
        mime = 'image/svg+xml' if ext == 'svg' else f"image/{'jpeg' if ext == 'jpg' else ext}"
        raw_b64 = base64.b64encode(dropin.read_bytes()).decode('ascii')
        logo_val = f"data:{mime};base64,{raw_b64}"

    return {
        'site_name': site_name,
        'logo_src': logo_val,
        'dropin_logo_path': str(dropin) if dropin else None,
        'using_placeholder': (logo_val == '/beat-logo.png'),
    }


def _load_logo_image_reader(logo_src):
    """Loads a raster PNG/JPEG logo into a ReportLab ImageReader for Certificate PDFs."""
    try:
        if isinstance(logo_src, str) and logo_src.startswith('data:image/') and 'base64,' in logo_src:
            header, b64_data = logo_src.split('base64,', 1)
            if 'svg' not in header.lower():
                raw = base64.b64decode(b64_data)
                return ImageReader(BytesIO(raw))

        if isinstance(logo_src, str) and logo_src.startswith('/media/'):
            rel = logo_src.replace('/media/', '', 1)
            media_path = Path(settings.MEDIA_ROOT) / rel
            if media_path.is_file() and media_path.suffix.lower() in ('.png', '.jpg', '.jpeg'):
                return ImageReader(str(media_path))

        dropin = find_dropin_assets_logo()
        if dropin and dropin.suffix.lower() in ('.png', '.jpg', '.jpeg'):
            return ImageReader(str(dropin))

        placeholder = Path(settings.BASE_DIR).parent / 'frontend' / 'public' / 'beat-logo.png'
        if placeholder.is_file():
            return ImageReader(str(placeholder))
    except Exception:
        return None
    return None


def _build_branded_html_email(recipient_name, title, message, link, portal_url='http://localhost:5173'):
    brand = resolve_portal_branding()
    site_name = html_escape(brand['site_name'])
    logo_src = brand['logo_src']
    if logo_src.startswith('/'):
        logo_img_url = f"{portal_url}{logo_src}"
    else:
        logo_img_url = logo_src
    safe_title = html_escape(title)
    safe_name = html_escape(recipient_name)
    safe_msg = html_escape(message).replace('\n', '<br/>')
    full_link = f"{portal_url}{link}" if link else portal_url
    return f"""<!DOCTYPE html>
<html lang="en">
<body style="margin:0;padding:24px;background:#F6F5FC;font-family:Sora,Inter,Arial,sans-serif;color:#1A1536;font-size:16px;line-height:1.5;">
  <div style="max-width:600px;margin:0 auto;background:#FFFFFF;border:1px solid #D7D3E9;border-radius:16px;overflow:hidden;">
    <div style="background:#4C3D9F;padding:20px 24px;display:flex;align-items:center;">
      <img src="{logo_img_url}" alt="{site_name}" style="height:36px;background:#FFFFFF;padding:4px 10px;border-radius:10px;margin-right:12px;" />
      <span style="color:#FFFFFF;font-size:18px;font-weight:700;">{site_name}</span>
    </div>
    <div style="padding:24px;">
      <h2 style="margin:0 0 12px 0;font-size:20px;color:#1A1536;">{safe_title}</h2>
      <p style="margin:0 0 16px 0;color:#261F47;">Hello {safe_name},</p>
      <p style="margin:0 0 24px 0;color:#261F47;">{safe_msg}</p>
      <a href="{full_link}" style="display:inline-block;padding:12px 22px;background:#4C3D9F;color:#FFFFFF;text-decoration:none;border-radius:10px;font-weight:600;font-size:14px;">Open Portal</a>
    </div>
    <div style="padding:14px 24px;background:#F6F5FC;border-top:1px solid #D7D3E9;font-size:12px;color:#4A436B;">
      Sent by {site_name} • Automated Portal Notification
    </div>
  </div>
</body>
</html>"""


def send_notification_and_email(
    recipient,
    title,
    message,
    notification_type='GENERAL',
    link='',
    event_id='',
    return_created_flag=False,
):
    """
    Rule 8 & Phase 9: Creates an in-portal Notification and triggers a branded HTML + text
    EmailLog + SMTP email from the same domain event, strictly de-duplicated per (event_id, recipient).
    """
    resolved_event_id = (
        event_id
        or f"{notification_type.lower()}:{recipient.id}:{uuid.uuid4().hex[:10]}"
    )

    if event_id:
        existing_notif = Notification.objects.filter(
            event_id=resolved_event_id,
            recipient=recipient
        ).first()
        if existing_notif:
            return (existing_notif, False) if return_created_flag else existing_notif

    notification, created = Notification.objects.get_or_create(
        event_id=resolved_event_id,
        recipient=recipient,
        defaults={
            'title': title,
            'message': message,
            'notification_type': notification_type,
            'link': link,
        }
    )

    if created and recipient.email:
        existing_email = EmailLog.objects.filter(
            event_id=resolved_event_id,
            recipient_email=recipient.email,
        ).first()
        if not existing_email:
            brand = resolve_portal_branding()
            recipient_name = recipient.get_full_name() or recipient.username
            subject = f"[{brand['site_name']}] {title}"
            email_body = f"""Hello {recipient_name},

{message}

Access the portal: http://localhost:5173{link if link else ''}

Best regards,
{brand['site_name']}
"""
            html_body = _build_branded_html_email(recipient_name, title, message, link)
            now_ts = timezone.now()
            delivery_status = EmailLog.DeliveryStatus.SENT
            err_msg = ''
            try:
                send_mail(
                    subject=subject,
                    message=email_body,
                    html_message=html_body,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[recipient.email],
                    fail_silently=False
                )
            except Exception as e:
                delivery_status = EmailLog.DeliveryStatus.FAILED
                err_msg = str(e)

            EmailLog.objects.get_or_create(
                event_id=resolved_event_id,
                recipient_email=recipient.email,
                defaults={
                    'recipient_user': recipient,
                    'subject': subject,
                    'body': email_body,
                    'status': delivery_status,
                    'error_message': err_msg,
                    'retry_count': 0,
                    'last_attempt_at': now_ts,
                }
            )

    return (notification, created) if return_created_flag else notification


def retry_email_log(email_log):
    """
    Phase 6: Retries delivery of an EmailLog entry, incrementing `retry_count`,
    recording `last_attempt_at`, and updating `status` (`SENT` / `FAILED`) + `error_message`.
    """
    email_log.retry_count = (email_log.retry_count or 0) + 1
    email_log.last_attempt_at = timezone.now()
    try:
        send_mail(
            subject=email_log.subject,
            message=email_log.body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email_log.recipient_email],
            fail_silently=False,
        )
        email_log.status = EmailLog.DeliveryStatus.SENT
        email_log.error_message = ''
    except Exception as e:
        email_log.status = EmailLog.DeliveryStatus.FAILED
        email_log.error_message = str(e)

    email_log.save(update_fields=['retry_count', 'last_attempt_at', 'status', 'error_message'])
    return email_log


def generate_certificate_pdf(certificate):
    """
    Phase 5: Generates a Completion Certificate PDF using ReportLab ( uncompressed so text
    is verifiable and readable across PDF viewers) rendered from the Admin-configurable
    CertificateTemplate (organisation, program_title, body_text, signatory_name,
    signatory_title, accent_color) + intern name, start/end dates, issue date, and unique ID.
    """
    intern = certificate.intern
    period = getattr(certificate, 'internship_period', None)
    tpl = CertificateTemplate.objects.first()

    org_name = (tpl.organisation if tpl else 'Beat Education').strip()
    prog_title = (tpl.program_title if tpl else f"{intern.department or 'Data Analytics'} Internship Program").strip()
    body_text = (tpl.body_text if tpl else 'has successfully completed the internship program').strip()
    signatory_name = (tpl.signatory_name if tpl else 'Authorised Signatory').strip()
    signatory_title = (tpl.signatory_title if tpl else 'Program Director').strip()
    accent_hex = (tpl.accent_color if tpl else '#4C3D9F').strip() or '#4C3D9F'
    if not accent_hex.startswith('#'):
        accent_hex = f"#{accent_hex}"

    period_suffix = f"-P{period.period_number}" if period else ""
    cert_number = (
        certificate.certificate_number
        or f"CERT-{timezone.now().strftime('%Y%m%d')}{period_suffix}-{uuid.uuid4().hex[:6].upper()}"
    )
    certificate.certificate_number = cert_number

    start_dt = certificate.start_date or (period.start_date if period else intern.start_date) or timezone.now().date()
    end_dt = certificate.end_date or (period.end_date if period else intern.end_date) or timezone.now().date()
    comp_dt = certificate.completion_date or (period.completion_date if period else timezone.now().date())

    buffer = BytesIO()
    # pageCompression=0 keeps PDF streams uncompressed so template text & dates are directly verifiable
    p = canvas.Canvas(buffer, pagesize=landscape(letter), pageCompression=0)
    width, height = landscape(letter)

    try:
        primary_color = colors.HexColor(accent_hex)
    except Exception:
        primary_color = colors.HexColor('#1E3A8A')

    # Background frame & double border
    p.setStrokeColor(primary_color)
    p.setLineWidth(6)
    p.rect(20, 20, width - 40, height - 40)

    p.setStrokeColor(colors.HexColor('#D97706'))
    p.setLineWidth(2)
    p.rect(26, 26, width - 52, height - 52)

    # Phase 9: Embed active portal brand logo in top-left of certificate
    brand = resolve_portal_branding()
    logo_reader = _load_logo_image_reader(brand['logo_src'])
    if logo_reader is not None:
        try:
            p.drawImage(logo_reader, 46, height - 102, width=88, height=44, preserveAspectRatio=True, mask='auto')
        except Exception:
            pass

    # Header / Organisation from CertificateTemplate
    p.setFont("Helvetica-Bold", 20)
    p.setFillColor(primary_color)
    p.drawCentredString(width / 2.0, height - 68, org_name.upper())

    p.setFont("Helvetica-Bold", 13)
    p.setFillColor(colors.HexColor('#334155'))
    period_header = f"{prog_title} ({period.period_title})" if period else prog_title
    p.drawCentredString(width / 2.0, height - 92, period_header)

    # Title
    p.setFont("Helvetica-Bold", 32)
    p.setFillColor(colors.HexColor('#0F172A'))
    p.drawCentredString(width / 2.0, height - 142, "CERTIFICATE OF COMPLETION")

    p.setFont("Helvetica-Oblique", 13)
    p.setFillColor(colors.HexColor('#475569'))
    p.drawCentredString(width / 2.0, height - 170, "This is proudly presented to")

    # Recipient Name
    intern_name = intern.get_full_name() or intern.username
    p.setFont("Helvetica-Bold", 26)
    p.setFillColor(primary_color)
    p.drawCentredString(width / 2.0, height - 208, intern_name)

    # Line under name
    p.setStrokeColor(colors.HexColor('#93C5FD'))
    p.setLineWidth(1.5)
    name_width = min(400, max(260, len(intern_name) * 14))
    p.line((width - name_width) / 2.0, height - 218, (width + name_width) / 2.0, height - 218)

    # Narrative from CertificateTemplate
    p.setFont("Helvetica", 13)
    p.setFillColor(colors.HexColor('#1E293B'))
    p.drawCentredString(width / 2.0, height - 252, body_text)
    p.drawCentredString(
        width / 2.0,
        height - 274,
        f"Internship Period: {start_dt} to {end_dt} | Completion Date: {comp_dt}"
    )

    # Key details
    mentor_user = certificate.completed_by_mentor or (period.assigned_mentor if period else None) or intern.assigned_mentor
    mentor_name = (mentor_user.get_full_name() or mentor_user.username) if mentor_user else "Assigned Mentor"
    completed_projects_count = intern.project_assignments.filter(status='COMPLETED').count()

    p.setFont("Helvetica-Bold", 11)
    p.setFillColor(colors.HexColor('#1E293B'))
    p.drawString(60, 150, f"Department & Source: {intern.department or 'Data Analytics'} ({intern.source or 'BEAT'})")
    p.drawString(60, 130, f"Completed Projects: {completed_projects_count} | Period: {period.period_title if period else 'Full Track'}")
    p.drawString(60, 110, f"Certificate ID: {cert_number}")

    # Left Signature: Approving Mentor
    p.setStrokeColor(colors.HexColor('#475569'))
    p.setLineWidth(1)
    p.line(width - 460, 95, width - 290, 95)
    p.setFont("Helvetica-Bold", 10)
    p.setFillColor(colors.HexColor('#0F172A'))
    p.drawCentredString(width - 375, 80, mentor_name)
    p.setFont("Helvetica", 9)
    p.setFillColor(colors.HexColor('#475569'))
    p.drawCentredString(width - 375, 68, "Approving Mentor")

    # Right Signature: Template Signatory / HR Approval
    p.line(width - 250, 95, width - 70, 95)
    p.setFont("Helvetica-Bold", 10)
    p.setFillColor(colors.HexColor('#0F172A'))
    p.drawCentredString(width - 160, 80, signatory_name)
    p.setFont("Helvetica", 9)
    p.setFillColor(colors.HexColor('#475569'))
    p.drawCentredString(width - 160, 68, signatory_title)

    # Issue Date
    issue_date = timezone.now().strftime("%Y-%m-%d")
    p.setFont("Helvetica-Oblique", 9)
    p.setFillColor(colors.HexColor('#64748B'))
    p.drawString(60, 50, f"Issue Date: {issue_date} • Officially verified by {org_name}")

    p.showPage()
    p.save()

    buffer.seek(0)
    file_name = f"Certificate_{cert_number}.pdf"
    certificate.certificate_file.save(file_name, ContentFile(buffer.getvalue()), save=False)
    certificate.save()
    return certificate
