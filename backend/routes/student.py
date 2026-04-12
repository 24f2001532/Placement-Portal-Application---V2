from flask import Blueprint, jsonify, request
import json
from extensions import db, safe_redis_get, safe_redis_setex
from models import User, StudentProfile, PlacementDrive, Application
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from tasks import export_student_applications_csv
import threading
import uuid


fallback_tasks = {}

student_bp = Blueprint('student', __name__)

def get_student_profile():
    identity = json.loads(get_jwt_identity())
    if identity['role'] != 'student':
        return None
    return StudentProfile.query.filter_by(user_id=identity['id']).first()

@student_bp.route('/profile', methods=['GET'])
@jwt_required()
def profile():
    student = get_student_profile()
    if not student: return jsonify({'message': 'Unauthorized'}), 403
    return jsonify({
        'full_name': student.full_name,
        'branch': student.branch,
        'cgpa': student.cgpa,
        'graduation_year': student.graduation_year,
        'resume_url': student.resume_url
    }), 200

@student_bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    student = get_student_profile()
    if not student: return jsonify({'message': 'Unauthorized'}), 403
    
    data = request.json
    if 'full_name' in data: student.full_name = data['full_name']
    if 'branch' in data: student.branch = data['branch']
    if 'cgpa' in data: student.cgpa = float(data['cgpa'])
    if 'graduation_year' in data: student.graduation_year = int(data['graduation_year'])
    if 'resume_url' in data: student.resume_url = data['resume_url']
    
    db.session.commit()
    return jsonify({'message': 'Profile updated successfully'}), 200

@student_bp.route('/drives', methods=['GET'])
@jwt_required()
def get_available_drives():
    student = get_student_profile()
    if not student: return jsonify({'message': 'Unauthorized'}), 403
    
    cache_key = f"student_drives_{student.id}"
    cached_data = safe_redis_get(cache_key)
    if cached_data:
        return jsonify(json.loads(cached_data)), 200
    
    drives = PlacementDrive.query.filter_by(status='Approved').filter(PlacementDrive.deadline > datetime.utcnow()).all()
    
    result = []
    for d in drives:
        eligible = student.cgpa >= d.eligibility_cgpa and (d.eligibility_branch == 'All' or d.eligibility_branch == student.branch)
        result.append({
            'id': d.id,
            'company_name': d.company.company_name,
            'job_title': d.job_title,
            'description': d.description,
            'eligibility_branch': d.eligibility_branch,
            'eligibility_cgpa': d.eligibility_cgpa,
            'deadline': d.deadline.isoformat(),
            'eligible': eligible
        })
        
    safe_redis_setex(cache_key, 300, json.dumps(result))
    return jsonify(result), 200

@student_bp.route('/apply/<int:drive_id>', methods=['POST'])
@jwt_required()
def apply(drive_id):
    student = get_student_profile()
    if not student: return jsonify({'message': 'Unauthorized'}), 403
    
    drive = PlacementDrive.query.filter_by(id=drive_id, status='Approved').first_or_404()
    
    if drive.deadline < datetime.utcnow():
        return jsonify({'message': 'Deadline has passed'}), 400
        
    if student.cgpa < drive.eligibility_cgpa or (drive.eligibility_branch != 'All' and student.branch != drive.eligibility_branch):
        return jsonify({'message': 'Not eligible for this drive'}), 400
        
    if Application.query.filter_by(student_id=student.id, drive_id=drive.id).first():
        return jsonify({'message': 'Already applied to this drive'}), 400
        
    app = Application(student_id=student.id, drive_id=drive.id)
    db.session.add(app)
    db.session.commit()
    
    return jsonify({'message': 'Successfully applied'}), 200

@student_bp.route('/applications', methods=['GET'])
@jwt_required()
def my_applications():
    student = get_student_profile()
    if not student: return jsonify({'message': 'Unauthorized'}), 403
    
    apps = Application.query.filter_by(student_id=student.id).all()
    result = [{
        'application_id': a.id,
        'drive_id': a.drive.id,
        'company_name': a.drive.company.company_name,
        'job_title': a.drive.job_title,
        'status': a.status,
        'applied_on': a.application_date.isoformat(),
        'interview_date': a.interview_date.isoformat() if a.interview_date else None
    } for a in apps]
    return jsonify(result), 200

@student_bp.route('/export', methods=['POST'])
@jwt_required()
def export_history():
    student = get_student_profile()
    if not student: return jsonify({'message': 'Unauthorized'}), 403
    
    try:
        
        task = export_student_applications_csv.delay(student.id)
        return jsonify({'message': 'Export started', 'task_id': task.id}), 202
    except BaseException:
       
        task_id = str(uuid.uuid4())
        fallback_tasks[task_id] = {'state': 'PENDING', 'result': None}
        
        def run_fallback(sid, tid):
            
            res = export_student_applications_csv(sid)
            fallback_tasks[tid] = {'state': 'COMPLETED', 'result': res}
            
        t = threading.Thread(target=run_fallback, args=(student.id, task_id))
        t.start()
        
        return jsonify({'message': 'Export started (fallback mode)', 'task_id': task_id}), 202

@student_bp.route('/export/status/<task_id>', methods=['GET'])
@jwt_required()
def export_status(task_id):
    student = get_student_profile()
    if not student: return jsonify({'message': 'Unauthorized'}), 403
    
    # Priority check isolated memory map
    if task_id in fallback_tasks:
        entry = fallback_tasks[task_id]
        if entry['state'] == 'PENDING':
             return jsonify({'status': 'Processing'})
        else:
             return jsonify({'status': 'Completed', 'result': entry['result']})
             
    try:
        task = export_student_applications_csv.AsyncResult(task_id)
        if task.state == 'PENDING':
            return jsonify({'status': 'Processing'})
        elif task.state != 'FAILURE':
            return jsonify({'status': 'Completed', 'result': task.result})
        return jsonify({'status': 'Failed'}), 500
    except BaseException:
        return jsonify({'status': 'Processing'})
