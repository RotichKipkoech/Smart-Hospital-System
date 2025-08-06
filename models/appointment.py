from datetime import datetime
from enum import Enum
from extensions import db

class AppointmentStatus(Enum):
    SCHEDULED = 'scheduled'
    CHECKED_IN = 'checked_in'
    IN_PROGRESS = 'in_progress'
    COMPLETED = 'completed'
    CANCELLED = 'cancelled'
    NO_SHOW = 'no_show'

class UrgencyLevel(Enum):
    LOW = 3
    MEDIUM = 2
    HIGH = 1
    EMERGENCY = 0

class Appointment(db.Model):
    __tablename__ = 'appointments'
    
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id'), nullable=False)
    department = db.Column(db.String(50), nullable=False, index=True)
    urgency_level = db.Column(db.Integer, nullable=False, default=UrgencyLevel.MEDIUM.value)
    scheduled_time = db.Column(db.DateTime, nullable=False, index=True)
    duration = db.Column(db.Integer, default=30)  # in minutes
    actual_checkin = db.Column(db.DateTime)
    actual_start = db.Column(db.DateTime)
    actual_end = db.Column(db.DateTime)
    status = db.Column(db.String(20), default=AppointmentStatus.SCHEDULED.value, nullable=False)
    symptoms = db.Column(db.Text)
    diagnosis = db.Column(db.Text)
    treatment_notes = db.Column(db.Text)
    prescribed_medication = db.Column(db.Text)
    assigned_doctor_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    assigned_room_id = db.Column(db.Integer, db.ForeignKey('resources.id'))
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))  # staff who created
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    patient = db.relationship('Patient', foreign_keys=[patient_id], backref='patient_appointments')
    doctor = db.relationship('User', foreign_keys=[assigned_doctor_id], backref='doctor_appointments')
    room = db.relationship('Resource', foreign_keys=[assigned_room_id], backref='room_appointments')
    creator = db.relationship('User', foreign_keys=[created_by])

    def __init__(self, **kwargs):
        super(Appointment, self).__init__(**kwargs)
        if not self.duration:
            # Set default duration based on urgency
            self.duration = 60 if self.urgency_level == UrgencyLevel.HIGH.value else 30

    @property
    def is_past_due(self):
        return self.status == AppointmentStatus.SCHEDULED.value and \
               self.scheduled_time < datetime.utcnow()

    @property
    def time_until_appointment(self):
        if self.status == AppointmentStatus.SCHEDULED.value:
            return self.scheduled_time - datetime.utcnow()
        return None

    def check_in(self):
        self.status = AppointmentStatus.CHECKED_IN.value
        self.actual_checkin = datetime.utcnow()

    def complete(self, notes=None):
        self.status = AppointmentStatus.COMPLETED.value
        self.actual_end = datetime.utcnow()
        if notes:
            self.treatment_notes = notes

    def __repr__(self):
        return f'<Appointment {self.id} - {self.department} ({self.scheduled_time.strftime("%Y-%m-%d %H:%M")})>'