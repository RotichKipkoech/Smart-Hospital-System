from flask import Blueprint, render_template, redirect, url_for, flash, request
from datetime import datetime
from extensions import db
from utils.helpers import format_datetime
from utils.notifications import create_notification

def create_kiosk_blueprint():
    kiosk_bp = Blueprint('kiosk', __name__, url_prefix='/kiosk')
    
    # Late imports inside the blueprint creation function
    from models.patient import Patient
    from models.appointment import Appointment
    from models.resource import Resource
    from models.user import User  # For doctor notifications

    @kiosk_bp.route('/checkin', methods=['GET', 'POST'])
    def checkin():
        if request.method == 'POST':
            identifier = request.form.get('identifier')
            
            patient = Patient.query.filter(
                (Patient.medical_record_number == identifier) |
                (Patient.phone == identifier)
            ).first()
            
            if not patient:
                flash('Patient not found. Please see the reception desk.', 'danger')
                return redirect(url_for('kiosk.checkin'))
            
            today = datetime.today().date()
            appointments = Appointment.query.filter(
                Appointment.patient_id == patient.id,
                db.func.date(Appointment.scheduled_time) == today,
                Appointment.status == 'scheduled'
            ).all()
            
            if not appointments:
                flash('No appointments found for today. Please see the reception desk.', 'warning')
                return redirect(url_for('kiosk.checkin'))
            
            return render_template('kiosk/confirm_checkin.html',
                                patient=patient,
                                appointments=appointments,
                                format_datetime=format_datetime)
        
        return render_template('kiosk/checkin.html')

    @kiosk_bp.route('/confirm_checkin/<int:appointment_id>')
    def confirm_checkin(appointment_id):
        appointment = Appointment.query.get_or_404(appointment_id)
        
        # Update appointment status
        appointment.status = 'checked_in'
        appointment.actual_checkin = datetime.now()
        
        # Update room status if assigned
        if appointment.assigned_room_id:
            room = Resource.query.get(appointment.assigned_room_id)
            if room:
                room.current_status = 'in_use'
                room.current_patient_id = appointment.patient_id
        
        db.session.commit()
        
        # Notify staff if assigned
        if appointment.assigned_doctor_id:
            create_notification(
                recipient_id=appointment.assigned_doctor_id,
                recipient_type='staff',
                message=f"Patient {appointment.patient.full_name} has checked in",
                link='staff.view_appointment',
                link_args={'appointment_id': appointment.id}

            )
        
        flash(f'Checked in successfully for your {appointment.department} appointment', 'success')
        return render_template('kiosk/checkin_complete.html',
                             appointment=appointment,
                             format_datetime=format_datetime)

    @kiosk_bp.route('/wayfinding/<int:appointment_id>')
    def wayfinding(appointment_id):
        appointment = Appointment.query.get_or_404(appointment_id)
        
        # Get directions information
        directions = {
            'department': appointment.department,
            'room': None,
            'floor': None
        }
        
        if appointment.assigned_room_id:
            room = Resource.query.get(appointment.assigned_room_id)
            if room:
                directions['room'] = room.identifier
                directions['floor'] = room.location.split(',')[0] if room.location else None
        
        return render_template('kiosk/wayfinding.html',
                             appointment=appointment,
                             directions=directions,
                             format_datetime=format_datetime)

    @kiosk_bp.route('/emergency')
    def emergency():
        """Emergency contact and instructions"""
        return render_template('kiosk/emergency.html')

    @kiosk_bp.route('/help')
    def help():
        """Kiosk help information"""
        return render_template('kiosk/help.html')

    return kiosk_bp