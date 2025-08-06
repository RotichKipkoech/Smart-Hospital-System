from datetime import datetime
from enum import Enum
from extensions import db

class NotificationType(Enum):
    APPOINTMENT = 'appointment'
    SYSTEM = 'system'
    MEDICAL = 'medical'
    PAYMENT = 'payment'
    REMINDER = 'reminder'

class Notification(db.Model):
    __tablename__ = 'notifications'
    
    id = db.Column(db.Integer, primary_key=True)
    recipient_type = db.Column(db.String(10), nullable=False)  # 'user' or 'patient'
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id'))
    message = db.Column(db.String(500), nullable=False)  # Increased length
    notification_type = db.Column(db.String(20), default=NotificationType.SYSTEM.value)
    is_read = db.Column(db.Boolean, default=False, nullable=False)
    is_archived = db.Column(db.Boolean, default=False)  # Added for notification management
    link = db.Column(db.String(200))  # Increased length
    priority = db.Column(db.Integer, default=1)  # 1=normal, 2=important, 3=urgent
    expires_at = db.Column(db.DateTime)  # For temporary notifications
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    read_at = db.Column(db.DateTime)  # Added read timestamp
    link_args = db.Column(db.JSON, nullable=True) 

    # Relationships
    user = db.relationship('User', foreign_keys=[user_id], backref='user_notifications')
    patient = db.relationship('Patient', foreign_keys=[patient_id], backref='patient_notifications')

    def __init__(self, **kwargs):
        super(Notification, self).__init__(**kwargs)
        if not self.recipient_type:
            self.recipient_type = 'user' if self.user_id else 'patient'

    def mark_as_read(self):
        self.is_read = True
        self.read_at = datetime.utcnow()

    def mark_as_unread(self):
        self.is_read = False
        self.read_at = None

    @property
    def recipient(self):
        return self.user if self.recipient_type == 'user' else self.patient

    @property
    def is_expired(self):
        return self.expires_at and self.expires_at < datetime.utcnow()

    @property
    def time_since_created(self):
        return datetime.utcnow() - self.created_at

    def __repr__(self):
        return f'<Notification {self.id} [{self.notification_type}] to {self.recipient_type} {self.user_id or self.patient_id}>'