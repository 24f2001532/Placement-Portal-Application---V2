from celery import Celery
from celery.schedules import crontab
import os
import csv
import json
import requests
from datetime import datetime, timedelta

def make_celery(app_name=__name__):
    broker_url = os.environ.get('CELERY_BROKER_URL', 'redis://127.0.0.1:6379/0')
    backend_url = os.environ.get('CELERY_RESULT_BACKEND', 'redis://127.0.0.1:6379/0')
    celery_app = Celery(app_name, broker=broker_url, backend=backend_url)
    celery_app.conf.broker_connection_retry_on_startup = True

    celery_app.conf.beat_schedule = {
        'run-daily-reminders': {
            'task': 'tasks.send_daily_reminder',
            'schedule': crontab(hour=9, minute=0), # Daily at 9:00 AM
        },
        'run-monthly-report': {
            'task': 'tasks.send_monthly_activity_report',
            'schedule': crontab(0, 0, day_of_month='1'), # 1st of every month
        }
    }
    celery_app.conf.timezone = 'UTC'
    return celery_app

celery = make_celery()

@celery.task(name="tasks.send_daily_reminder")
def send_daily_reminder():
    from app import create_app
    from models import Application
    app = create_app()
    with app.app_context():
        # Query specific scheduled interviews triggering explicitly within 3 days
        upcoming_interviews = Application.query.filter(
            Application.status.in_(['Shortlisted', 'Selected']),
            Application.interview_date > datetime.utcnow(),
            Application.interview_date <= datetime.utcnow() + timedelta(days=3)
        ).all()
        
        # Simulate G-Chat / SMS webhook execution directly natively
        webhook_url = "https://mock-google-chat-webhook-url.com/reminders"
        print(f"[{datetime.utcnow()}] [Daily Interview Reminder Job] Intercepted {len(upcoming_interviews)} specific upcoming interviews within 72 bounds.")
        
        for app_rec in upcoming_interviews:
            payload = { 
                "text": f"G-Chat Alert: Hello {app_rec.student.full_name}, reminder that your scheduled interview with {app_rec.drive.company.company_name} is set for {app_rec.interview_date.strftime('%Y-%m-%d %H:%M')}. Good luck!" 
            }
            # requests.post(webhook_url, json=payload)
            print(f"--> [WEBHOOK] Successfully dispatched via hook: {json.dumps(payload)}")
            
        return "Interview GChat/SMS reminders processed securely"

@celery.task(name="tasks.send_monthly_activity_report")
def send_monthly_activity_report():
    from app import create_app
    from models import CompanyProfile, PlacementDrive, Application
    app = create_app()
    with app.app_context():
        companies = CompanyProfile.query.all()
        print(f"[{datetime.utcnow()}] [Monthly Company Report Job] Executing HTML generation iteratively across {len(companies)} employer instances.")
        
        for c in companies:
            total_drives = PlacementDrive.query.filter_by(company_id=c.id).count()
            
            # Aggregate specific arrays natively
            company_drives = PlacementDrive.query.filter_by(company_id=c.id).all()
            drive_ids = [d.id for d in company_drives]
            applications_total = Application.query.filter(Application.drive_id.in_(drive_ids)).count() if drive_ids else 0
            selected_total = Application.query.filter(Application.drive_id.in_(drive_ids), Application.status == 'Selected').count() if drive_ids else 0
            
            html_payload = f"""
            <html>
            <body>
                <h2>Monthly Placement Report for {c.company_name} ({datetime.utcnow().strftime('%B %Y')})</h2>
                <p>Hello {c.hr_contact}, here is your comprehensive institutional placement iteration:</p>
                <ul>
                    <li><strong>Total Drives Hosted:</strong> {total_drives}</li>
                    <li><strong>Total Student Applications Processed:</strong> {applications_total}</li>
                    <li><strong>Total Candidates Selected/Hired:</strong> {selected_total}</li>
                </ul>
            </body>
            </html>
            """
            # Simulated SMTP outbound
            print(f"--> [SMTP MAILER] Simulated dispatching Monthly HTML Report to: {c.company_name} / {c.user.email} securely.")
            
        return "Company HTML Monthly metrics pushed securely"

@celery.task(name="tasks.export_student_applications_csv")
def export_student_applications_csv(student_id):
    from extensions import db
    from models import Application, StudentProfile, PlacementDrive, CompanyProfile
    from app import create_app
    
    app = create_app()
    with app.app_context():
        applications = db.session.query(Application, PlacementDrive, CompanyProfile).join(
            PlacementDrive, Application.drive_id == PlacementDrive.id
        ).join(
            CompanyProfile, PlacementDrive.company_id == CompanyProfile.id
        ).filter(Application.student_id == student_id).all()
        
        filename = f"export_student_{student_id}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}.csv"
        filepath = os.path.join(app.root_path, 'static', 'exports', filename)
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        with open(filepath, 'w', newline='') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(['Student ID', 'Application ID', 'Company Name', 'Drive Title', 'Application Status', 'Application Date', 'Interview Date'])
            for app_rec, drive, company in applications:
                writer.writerow([
                    student_id,
                    app_rec.id,
                    company.company_name,
                    drive.job_title,
                    app_rec.status,
                    app_rec.application_date.strftime('%Y-%m-%d'),
                    app_rec.interview_date.strftime('%Y-%m-%d %H:%M') if app_rec.interview_date else 'N/A'
                ])
                
        print(f"[{datetime.utcnow()}] [Export Task] CSV successfully exported spanning {len(applications)} rows.")
        return {'status': 'completed', 'file_url': f"/static/exports/{filename}"}

@celery.task(name="tasks.export_company_applications_csv")
def export_company_applications_csv(company_id):
    from extensions import db
    from models import Application, StudentProfile, PlacementDrive
    from app import create_app
    
    app = create_app()
    with app.app_context():
        applications = db.session.query(Application, StudentProfile, PlacementDrive).join(
            PlacementDrive, Application.drive_id == PlacementDrive.id
        ).join(
            StudentProfile, Application.student_id == StudentProfile.id
        ).filter(PlacementDrive.company_id == company_id).all()
        
        filename = f"export_company_{company_id}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}.csv"
        filepath = os.path.join(app.root_path, 'static', 'exports', filename)
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        with open(filepath, 'w', newline='') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(['Application ID', 'Job Title', 'Student Name', 'Branch', 'CGPA', 'Application Status', 'Application Date', 'Interview Date'])
            for app_rec, student, drive in applications:
                writer.writerow([
                    app_rec.id,
                    drive.job_title,
                    student.full_name,
                    student.branch,
                    student.cgpa,
                    app_rec.status,
                    app_rec.application_date.strftime('%Y-%m-%d'),
                    app_rec.interview_date.strftime('%Y-%m-%d %H:%M') if app_rec.interview_date else 'N/A'
                ])
                
        print(f"[{datetime.utcnow()}] [Export Task] Employer Async Batch CSV generated safely.")
        return {'status': 'completed', 'file_url': f"/static/exports/{filename}"}
