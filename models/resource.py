from extensions import db
from datetime import datetime

class Resource(db.Model):
    __tablename__ = 'resources'  # Explicit table name
    
    id = db.Column(db.Integer, primary_key=True)
    type = db.Column(db.String(20), nullable=False)  # room, equipment, vehicle, etc.
    identifier = db.Column(db.String(50), unique=True, nullable=False, index=True)
    name = db.Column(db.String(100))  # Added human-readable name
    current_status = db.Column(db.String(20), default='available')  # available, in_use, maintenance
    department = db.Column(db.String(50), nullable=False)  # Added department association
    location = db.Column(db.String(100), nullable=False)
    specialization = db.Column(db.String(50))  # For specialized equipment/rooms
    capacity = db.Column(db.Integer)  # For rooms/vehicles
    is_active = db.Column(db.Boolean, default=True)
    last_maintenance = db.Column(db.DateTime)  # Added maintenance tracking
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, 
                         onupdate=datetime.utcnow)

    # Relationships
    current_patient = db.relationship('Patient', 
                                    foreign_keys='Resource.current_patient_id',
                                    backref='current_resources')
    
    current_patient_id = db.Column(db.Integer, db.ForeignKey('patients.id'))

    appointments = db.relationship('Appointment', 
                                 foreign_keys='Appointment.assigned_room_id',
                                 backref='room_assignment', 
                                 lazy='dynamic')

    def __init__(self, **kwargs):
        super(Resource, self).__init__(**kwargs)
        if not self.identifier:
            self.generate_identifier()

    def generate_identifier(self):
        """Generate a unique identifier if not provided"""
        from uuid import uuid4
        self.identifier = f"{self.type[:3].upper()}-{uuid4().hex[:6].upper()}"

    @property
    def status_info(self):
        """Human-readable status information"""
        status_map = {
            'available': 'Available for use',
            'in_use': f"In use by {self.current_patient.full_name if self.current_patient else 'patient'}",
            'maintenance': 'Under maintenance'
        }
        return status_map.get(self.current_status, 'Status unknown')

    def set_maintenance(self, notes=None):
        """Put resource in maintenance status"""
        self.current_status = 'maintenance'
        self.current_patient_id = None
        self.maintenance_notes = notes
        self.last_maintenance = datetime.utcnow()

    def __repr__(self):
        return f'<Resource {self.type} {self.identifier} ({self.department})>'