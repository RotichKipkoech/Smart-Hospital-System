from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db
from models.user import User

class Patient(db.Model, UserMixin):
    __tablename__ = 'patients'  # Explicit table name
    
    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)  # Added index
    phone = db.Column(db.String(20), nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)  # Made non-nullable
    medical_record_number = db.Column(db.String(30), unique=True, index=True)  # Added index
    date_of_birth = db.Column(db.Date, nullable=False)  # Made non-nullable
    address = db.Column(db.String(200), nullable=False)  # Made non-nullable
    city = db.Column(db.String(50))  # Added
    state = db.Column(db.String(50))  # Added
    zip_code = db.Column(db.String(20))  # Added
    insurance_provider = db.Column(db.String(100))
    insurance_number = db.Column(db.String(50))
    emergency_contact_name = db.Column(db.String(100))  # Added
    emergency_contact_phone = db.Column(db.String(20))  # Added
    is_active = db.Column(db.Boolean, default=True)  # Added
    last_login = db.Column(db.DateTime)  # Added
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, 
                         onupdate=datetime.utcnow)  # Added
    doctor_id = db.Column(db.Integer, db.ForeignKey('users.id'))  # <-- Add this
    doctor = db.relationship('User', backref='patients_assigned', lazy=True)  # <-- And this



    # Relationships
    appointments = db.relationship('Appointment', 
                                 backref='patient_record', 
                                 lazy='dynamic', 
                                 cascade='all, delete-orphan')
    
    notifications = db.relationship('Notification', 
                                  backref='patient_notifications', 
                                  lazy='dynamic',
                                  cascade='all, delete-orphan')

    def __init__(self, **kwargs):
        super(Patient, self).__init__(**kwargs)
        if 'password' in kwargs:
            self.set_password(kwargs['password'])

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    @property
    def age(self):
        if self.date_of_birth:
            today = datetime.today()
            return today.year - self.date_of_birth.year - (
                (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day))
        return None

    def __repr__(self):
        return f'<Patient {self.full_name} (MRN: {self.medical_record_number})>'
    
from sqlalchemy import event
from sqlalchemy.orm import Session

@event.listens_for(Patient, 'before_insert')
def generate_medical_record_number(mapper, connection, target):
    if not target.medical_record_number and target.doctor:
        department = target.doctor.department.strip().upper()[:4]  # Take first 4 letters
        session = Session.object_session(target)

        if not session:
            raise RuntimeError("Session is not available")

        # Count existing patients assigned to doctors in same department
        count = (
            session.query(Patient)
            .join(Patient.doctor)
            .filter(User.department == target.doctor.department)
            .count()
        )

        next_number = str(count + 1).zfill(3)  # e.g., 001
        target.medical_record_number = f"{department}-{next_number}"