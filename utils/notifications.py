from flask import url_for
from extensions import db, socketio
from datetime import datetime

def create_notification(recipient_id, recipient_type, message, link=None, link_args=None):
    from models.notification import Notification  # Local import to avoid circularity

    # Build a proper Flask URL if link is a route name
    if link and not link.startswith('/'):
        try:
            link = url_for(link, **(link_args or {}))
        except Exception as e:
            print(f"[WARN] Failed to build URL for notification: {e}")
            # fallback to raw link if something fails
    
    notification = Notification(
        message=message,
        link=link,
        created_at=datetime.utcnow()
    )
    
    if recipient_type == 'patient':
        notification.patient_id = recipient_id
    else:
        notification.user_id = recipient_id
    
    db.session.add(notification)
    db.session.commit()
    
    socketio.emit('new_notification', {
        'recipient_id': recipient_id,
        'recipient_type': recipient_type,
        'message': message
    })

# Add this to utils/notifications.py
def get_unread_notifications(recipient_id, recipient_type):
    from models.notification import Notification  # Local import to avoid circularity
    
    query = Notification.query.filter_by(is_read=False)
    
    if recipient_type == 'patient':
        query = query.filter_by(patient_id=recipient_id)
    else:
        query = query.filter_by(user_id=recipient_id)
    
    return query.order_by(Notification.created_at.desc()).all()
def register_socketio_events(socketio):
    from models.notification import Notification  # Local import
    
    @socketio.on('mark_notification_read')
    def handle_mark_notification_read(data):
        notification = Notification.query.get(data['notification_id'])
        if notification:
            notification.is_read = True
            db.session.commit()