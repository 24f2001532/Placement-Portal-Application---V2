from flask import Blueprint, jsonify, request
import json
from extensions import db, safe_redis_get, safe_redis_setex
from models import User, CompanyProfile, PlacementDrive, StudentProfile, Application
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from tasks import export_company_applications_csv
import threading
import uuid


fallback_company_tasks = {}

company_bp = Blueprint('company', __name__)

def get_company_profile():
    identity = json.loads(get_jwt_identity())
    if identity['role'] != 'company':
        return None
    return CompanyProfile.query.filter_by(user_id=identity['id']).first()

@company_bp.route('/profile', methods=['GET'])
@jwt_required()
def profile():
    company = get_company_profile()
    if not company: return jsonify({'message': 'Unauthorized'}), 403
    return jsonify({
        'company_name': company.company_name,
        'hr_contact': company.hr_contact,
        'website': company.website,
        'approval_status': company.approval_status
    }), 200

@company_bp.route('/drives', methods=['GET'])
@jwt_required()
def get_drives():
    company = get_company_profile()
    if not company: return jsonify({'message': 'Unauthorized'}), 403
    
    drives = PlacementDrive.query.filter_by(company_id=company.id).all()
    result = [{
        'id': d.id,
        'job_title': d.job_title,
        'description': d.description,
        'eligibility_branch': d.eligibility_branch,
        'eligibility_cgpa': d.eligibility_cgpa,
        'deadline': d.deadline.isoformat(),
        'status': d.status,
        'applicants_count': len(d.applications)
    } for d in drives]
    return jsonify(result), 200

@company_bp.route('/drives', methods=['POST'])
@jwt_required()
def create_drive():
    company = get_company_profile()
    if not company: return jsonify({'message': 'Unauthorized'}), 403
    if company.approval_status != 'Approved':
        return jsonify({'message': 'Company not approved by admin yet'}), 403

    data = request.json
    try:
        deadline = datetime.fromisoformat(data['deadline'].replace('Z', '+00:00'))
    except ValueError:
        return jsonify({'message': 'Invalid deadline format'}), 400

    new_drive = PlacementDrive(
        company_id=company.id,
        job_title=data['job_title'],
        description=data['description'],
        eligibility_branch=data['eligibility_branch'],
        eligibility_cgpa=float(data['eligibility_cgpa']),
        deadline=deadline,
        status='Approved' if company.approval_status == 'Approved' else 'Pending'
    )
    db.session.add(new_drive)
    db.session.commit()
    msg = 'Drive successfully created and approved!' if company.approval_status == 'Approved' else 'Drive created and pending admin approval'
    return jsonify({'message': msg}), 201

@company_bp.route('/drives/<int:drive_id>/applications', methods=['GET'])
@jwt_required()
def get_drive_applications(drive_id):
    company = get_company_profile()
    if not company: return jsonify({'message': 'Unauthorized'}), 403
    
    drive = PlacementDrive.query.filter_by(id=drive_id, company_id=company.id).first_or_404()
    applications = Application.query.filter_by(drive_id=drive.id).all()
    
    result = [{
        'application_id': app.id,
        'student_name': app.student.full_name,
        'student_branch': app.student.branch,
        'student_cgpa': app.student.cgpa,
        'resume_url': app.student.resume_url,
        'status': app.status,
        'applied_on': app.application_date.isoformat(),
        'interview_date': app.interview_date.isoformat() if app.interview_date else None
    } for app in applications]
    return jsonify(result), 200

@company_bp.route('/applications/<int:app_id>/status', methods=['POST'])
@jwt_required()
def update_application_status(app_id):
    company = get_company_profile()
    if not company: return jsonify({'message': 'Unauthorized'}), 403
    
    application = Application.query.get_or_404(app_id)
    if application.drive.company_id != company.id:
        return jsonify({'message': 'Unauthorized'}), 403
        
    status = request.json.get('status')
    interview_date_str = request.json.get('interview_date')
    
    if status in ['Shortlisted', 'Selected', 'Rejected', 'Applied']:
        application.status = status
        
        if interview_date_str:
            try:
                application.interview_date = datetime.fromisoformat(interview_date_str.replace('Z', '+00:00'))
            except ValueError:
                return jsonify({'message': 'Invalid interview date format'}), 400
                
        db.session.commit()
        return jsonify({'message': 'Application updated successfully'}), 200
    return jsonify({'message': 'Invalid status'}), 400

@company_bp.route('/export', methods=['POST'])
@jwt_required()
def export_history():
    company = get_company_profile()
    if not company: return jsonify({'message': 'Unauthorized'}), 403
    
    try:
        task = export_company_applications_csv.delay(company.id)
        return jsonify({'message': 'Export started', 'task_id': task.id}), 202
    except BaseException:
        task_id = str(uuid.uuid4())
        fallback_company_tasks[task_id] = {'state': 'PENDING', 'result': None}
        
        def run_fallback(cid, tid):
            res = export_company_applications_csv(cid)
            fallback_company_tasks[tid] = {'state': 'COMPLETED', 'result': res}
            
        t = threading.Thread(target=run_fallback, args=(company.id, task_id))
        t.start()
        return jsonify({'message': 'Export started (fallback mode)', 'task_id': task_id}), 202

@company_bp.route('/export/status/<task_id>', methods=['GET'])
@jwt_required()
def export_status(task_id):
    company = get_company_profile()
    if not company: return jsonify({'message': 'Unauthorized'}), 403
    
    if task_id in fallback_company_tasks:
        entry = fallback_company_tasks[task_id]
        if entry['state'] == 'PENDING': return jsonify({'status': 'Processing'})
        else: return jsonify({'status': 'Completed', 'result': entry['result']})
             
    try:
        task = export_company_applications_csv.AsyncResult(task_id)
        if task.state == 'PENDING': return jsonify({'status': 'Processing'})
        elif task.state != 'FAILURE': return jsonify({'status': 'Completed', 'result': task.result})
        return jsonify({'status': 'Failed'}), 500
    except BaseException:
        return jsonify({'status': 'Processing'})
