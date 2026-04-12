from app import create_app
from extensions import db
from models import User
from werkzeug.security import generate_password_hash

app = create_app()

with app.app_context():
    db.create_all()
    print("Database tables created.")


    admin_email = 'admin@institute.edu'
    existing_admin = User.query.filter_by(role='admin', email=admin_email).first()
    if not existing_admin:
        admin_user = User(
            email=admin_email,
            password_hash=generate_password_hash('Admin123!'),
            role='admin',
            active=True
        )
        db.session.add(admin_user)
        db.session.commit()
        print(f"Admin user created with email: {admin_email} and password: Admin123!")
    else:
        print("Admin user already exists.")
