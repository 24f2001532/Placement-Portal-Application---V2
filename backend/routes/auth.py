from flask import Blueprint, request, jsonify
import json
import re
from extensions import db
from models import User, CompanyProfile, StudentProfile
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import create_access_token

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')
    role = data.get('role') 

    if not email or not password or role not in ['company', 'student']:
        return jsonify({'message': 'Invalid data'}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({'message': 'User already exists'}), 400

    user = User(
        email=email,
        password_hash=generate_password_hash(password),
        role=role
    )
    db.session.add(user)
    db.session.flush() 
    if role == 'company':
        company_name = data.get('company_name')
        hr_contact = data.get('hr_contact')
        website = data.get('website', '')
        if not company_name or not hr_contact:
            db.session.rollback()
            return jsonify({'message': 'Company details missing'}), 400
        
        profile = CompanyProfile(
            user_id=user.id,
            company_name=company_name,
            hr_contact=hr_contact,
            website=website
        )
        db.session.add(profile)
    elif role == 'student':
        full_name = data.get('full_name')
        branch = data.get('branch')
        cgpa = data.get('cgpa')
        graduation_year = data.get('graduation_year')
        
        if not all([full_name, branch, cgpa, graduation_year]):
            db.session.rollback()
            return jsonify({'message': 'Student details missing'}), 400
            
        
        try:
            cgpa_float = float(cgpa)
            if cgpa_float < 0.0 or cgpa_float > 10.0:
                raise ValueError()
        except ValueError:
            db.session.rollback()
            return jsonify({'message': 'CGPA strictly must be between 0.0 and 10.0'}), 400
            
        if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            db.session.rollback()
            return jsonify({'message': 'System demands valid structured email formats.'}), 400
            
        try:
            grad_yr = int(graduation_year)
            if grad_yr < 2020 or grad_yr > 2035:
                raise ValueError()
        except ValueError:
            db.session.rollback()
            return jsonify({'message': 'Graduation year is severely out of bounds.'}), 400
        
        profile = StudentProfile(
            user_id=user.id,
            full_name=full_name,
            branch=branch,
            cgpa=cgpa_float,
            graduation_year=grad_yr
        )
        db.session.add(profile)

    db.session.commit()
    return jsonify({'message': 'User created successfully'}), 201

@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')

    user = User.query.filter_by(email=email).first()

    if not user or not check_password_hash(user.password_hash, password):
        return jsonify({'message': 'Invalid credentials'}), 401
    
    if not user.active:
        return jsonify({'message': 'Your account has been deactivated'}), 403

    if user.role == 'company':
        if user.company_profile.approval_status != 'Approved':
             return jsonify({'message': 'Company account pending admin approval'}), 403

    access_token = create_access_token(identity=json.dumps({'id': user.id, 'role': user.role}))
    return jsonify(access_token=access_token, role=user.role), 200
