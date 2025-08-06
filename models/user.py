from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db  # Only import from extensions.py

class User(db.Model, UserMixin):
    __tablename__ = 'users'  # Explicit table name
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)  # Added index
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)  # Added index
    password_hash = db.Column(db.String(128), nullable=False)  # Made non-nullable
    role = db.Column(db.String(20), nullable=False)  # admin, doctor, nurse, receptionist
    first_name = db.Column(db.String(50), nullable=False)  # Made non-nullable
    last_name = db.Column(db.String(50), nullable=False)  # Made non-nullable
    department = db.Column(db.String(50))
    phone = db.Column(db.String(20))  # Added phone field
    is_active = db.Column(db.Boolean, default=True)
    last_login = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())  # Added creation timestamp
    updated_at = db.Column(db.DateTime, default=db.func.current_timestamp(), 
                         onupdate=db.func.current_timestamp())  # Added update timestamp

    # Relationships
    assigned_appointments = db.relationship('Appointment', 
                                         foreign_keys='Appointment.assigned_doctor_id',
                                         backref='assigned_doctor', 
                                         lazy='dynamic')
    
    notifications = db.relationship('Notification', 
                                  foreign_keys='Notification.user_id',
                                  backref='recipient_user',
                                  lazy='dynamic')

    def __init__(self, **kwargs):
        super(User, self).__init__(**kwargs)
        if 'password' in kwargs:
            self.set_password(kwargs['password'])

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    def __repr__(self):
        return f'<User {self.username} ({self.role})>'