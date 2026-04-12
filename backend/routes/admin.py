from flask import Blueprint, jsonify, request
import json
from extensions import db, safe_redis_get, safe_redis_setex
from models import User, CompanyProfile, PlacementDrive, StudentProfile, Application
from flask_jwt_extended import jwt_required, get_jwt_identity

admin_bp = Blueprint('admin', __name__)

def admin_required():
    identity = json.loads(get_jwt_identity())
    if identity['role'] != 'admin':
        return False
    return True

@admin_bp.route('/dashboard', methods=['GET'])
@jwt_required()
def dashboard_stats():
    if not admin_required(): return jsonify({'message': 'Unauthorized'}), 403
    
    cache_key = 'admin_dashboard_metrics'
    cached_data = safe_redis_get(cache_key)
    if cached_data:
        return jsonify(json.loads(cached_data)), 200
        
    total_students = StudentProfile.query.count()
    total_companies = CompanyProfile.query.count()
    total_drives = PlacementDrive.query.count()
    
    payload = {
        'total_students': total_students,
        'total_companies': total_companies,
        'total_drives': total_drives
    }
    safe_redis_setex(cache_key, 60, json.dumps(payload))
    return jsonify(payload), 200

@admin_bp.route('/companies', methods=['GET'])
@jwt_required()
def get_companies():
    if not admin_required(): return jsonify({'message': 'Unauthorized'}), 403
    companies = CompanyProfile.query.join(User).all()
    result = [{
        'id': c.id,
        'user_id': c.user_id,
        'email': c.user.email,
        'company_name': c.company_name,
        'approval_status': c.approval_status,
        'active': c.user.active
    } for c in companies]
    return jsonify(result), 200

@admin_bp.route('/students', methods=['GET'])
@jwt_required()
def get_students():
    if not admin_required(): return jsonify({'message': 'Unauthorized'}), 403
    students = StudentProfile.query.join(User).all()
    result = [{
        'id': s.id,
        'user_id': s.user_id,
        'email': s.user.email,
        'full_name': s.full_name,
        'branch': s.branch,
        'cgpa': s.cgpa,
        'graduation_year': s.graduation_year,
        'active': s.user.active
    } for s in students]
    return jsonify(result), 200

@admin_bp.route('/applications', methods=['GET'])
@jwt_required()
def get_applications():
    if not admin_required(): return jsonify({'message': 'Unauthorized'}), 403
    applications = Application.query.all()
    result = [{
        'id': a.id,
        'student_name': a.student.full_name,
        'student_branch': a.student.branch,
        'company_name': a.drive.company.company_name,
        'job_title': a.drive.job_title,
        'status': a.status,
        'applied_on': a.application_date.isoformat(),
        'interview_date': a.interview_date.isoformat() if a.interview_date else None
    } for a in applications]
    return jsonify(result), 200

@admin_bp.route('/companies/<int:company_id>/approve', methods=['POST'])
@jwt_required()
def approve_company(company_id):
    if not admin_required(): return jsonify({'message': 'Unauthorized'}), 403
    status = request.json.get('status')
    company = CompanyProfile.query.get_or_404(company_id)
    if status in ['Approved', 'Rejected']:
        company.approval_status = status
        
        # Cascade logic directly into the company's placement drives natively
        if status == 'Approved':
            for drive in company.drives:
                drive.status = 'Approved'
        elif status == 'Rejected':
            for drive in company.drives:
                drive.status = 'Cancelled'
                
        db.session.commit()
        return jsonify({'message': f'Company {status.lower()} successfully and all its drives synchronized'}), 200
    return jsonify({'message': 'Invalid status'}), 400

@admin_bp.route('/drives', methods=['GET'])
@jwt_required()
def get_drives():
    if not admin_required(): return jsonify({'message': 'Unauthorized'}), 403
    drives = PlacementDrive.query.all()
    result = [{
        'id': d.id,
        'company_name': d.company.company_name,
        'job_title': d.job_title,
        'status': d.status,
        'deadline': d.deadline.isoformat()
    } for d in drives]
    return jsonify(result), 200

@admin_bp.route('/drives/<int:drive_id>/approve', methods=['POST'])
@jwt_required()
def approve_drive(drive_id):
    if not admin_required(): return jsonify({'message': 'Unauthorized'}), 403
    status = request.json.get('status')
    drive = PlacementDrive.query.get_or_404(drive_id)
    if status in ['Approved', 'Rejected']:
        drive.status = status
        db.session.commit()
        return jsonify({'message': f'Drive {status.lower()} successfully'}), 200
    return jsonify({'message': 'Invalid status'}), 400

@admin_bp.route('/users/<int:user_id>/toggle_active', methods=['POST'])
@jwt_required()
def toggle_user_active(user_id):
    if not admin_required(): return jsonify({'message': 'Unauthorized'}), 403
    user = User.query.get_or_404(user_id)
    user.active = not user.active
    
    # Cascade Deactivation natively forcing Company Drives to Cancelled if blacklisted
    if user.role == 'company':
        if not user.active and user.company_profile:
            for drive in user.company_profile.drives:
                drive.status = 'Cancelled'
        elif user.active and user.company_profile and user.company_profile.approval_status == 'Approved':
            for drive in user.company_profile.drives:
                drive.status = 'Approved'
                
    db.session.commit()
    status_str = "activated" if user.active else "deactivated"
    return jsonify({'message': f'User {status_str} successfully'}), 200
