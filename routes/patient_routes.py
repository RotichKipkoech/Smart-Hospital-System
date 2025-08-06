from flask import Blueprint, render_template, redirect, url_for, flash, request, session
from datetime import datetime
from flask_login import login_required, current_user, login_user, logout_user
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db
from forms.patient_forms import PatientRegistrationForm, PatientLoginForm, PatientProfileForm
from forms.appointment_forms import AppointmentForm, TriageForm, RescheduleForm
from utils.scheduler import reschedule_appointment as reschedule_util
from utils.helpers import format_datetime

def create_patient_blueprint():
    patient_bp = Blueprint('patient', __name__, url_prefix='/patient')
    
    # Late imports inside the blueprint creation function
    from models.patient import Patient
    from models.appointment import Appointment
    from models.notification import Notification
    from utils.triage import calculate_urgency
    from utils.scheduler import schedule_appointment, reschedule_appointment
    from utils.notifications import create_notification

    @patient_bp.route('/register', methods=['GET', 'POST'])
    def register():
        if current_user.is_authenticated:
            return redirect(url_for('patient.dashboard'))
    
        form = PatientRegistrationForm()
        if form.validate_on_submit():
        # ✅ Check if email already exists
            existing_patient = Patient.query.filter_by(email=form.email.data).first()
            if existing_patient:
                flash('Email is already registered. Please use a different one or log in.', 'danger')
                return redirect(url_for('patient.register'))

        # ✅ Create the new patient
            patient = Patient(
            first_name=form.first_name.data,
            last_name=form.last_name.data,
            email=form.email.data,
            phone=form.phone.data,
            password_hash=generate_password_hash(form.password.data),
            date_of_birth=form.date_of_birth.data,
            address=form.address.data,
            insurance_provider=form.insurance_provider.data,
            insurance_number=form.insurance_number.data
        )
        
            db.session.add(patient)
            db.session.commit()
        
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('patient.login'))
    
        return render_template('patient/register.html', form=form)


    from flask import session

    @patient_bp.route('/login', methods=['GET', 'POST'])
    def login():  
        if current_user.is_authenticated:
            return redirect(url_for('patient.dashboard'))
    
        form = PatientLoginForm()
        if form.validate_on_submit():
            logout_user()
            session.clear()
            patient = Patient.query.filter_by(email=form.email.data).first()
            if patient and patient.check_password(form.password.data):
                login_user(patient)
                session["role"] = "patient"  # 👈 important
                patient.last_login = datetime.utcnow()
                db.session.commit()

                return redirect(url_for('patient.dashboard'))
            flash('Invalid email or password', 'danger')
        else:
            print("Form errors:", form.errors)
    
        return render_template('patient/login.html', form=form)


    @patient_bp.route('/logout')
    @login_required
    def logout():
        logout_user()
        session.pop("role", None)
        return redirect(url_for('patient.login'))

    @patient_bp.route('/dashboard')
    @login_required
    def dashboard():
        appointments = Appointment.query.filter_by(
            patient_id=current_user.id
        ).order_by(
            Appointment.scheduled_time.desc()
        ).limit(5).all()
        
        notifications = Notification.query.filter_by(
            patient_id=current_user.id,
            is_read=False
        ).order_by(
            Notification.created_at.desc()
        ).limit(5).all()
        
        return render_template('patient/dashboard.html', 
                            appointments=appointments,
                            notifications=notifications,
                            format_datetime=format_datetime)

    @patient_bp.route('/profile', methods=['GET', 'POST'])
    @login_required
    def profile():
        form = PatientProfileForm(obj=current_user)
        
        if form.validate_on_submit():
            current_user.first_name = form.first_name.data
            current_user.last_name = form.last_name.data
            current_user.phone = form.phone.data
            current_user.address = form.address.data
            current_user.insurance_provider = form.insurance_provider.data
            current_user.insurance_number = form.insurance_number.data
            
            db.session.commit()
            flash('Profile updated successfully!', 'success')
            return redirect(url_for('patient.profile'))
        
        return render_template('patient/profile.html', form=form)

    @patient_bp.route('/book_appointment', methods=['GET', 'POST'])
    @login_required
    def book_appointment():
        form = AppointmentForm()
        triage_form = TriageForm()
        
        if request.method == 'POST':
            if form.validate_on_submit() and triage_form.validate_on_submit():
                symptoms = triage_form.symptoms.data
                vital_signs = {
                    'bp_systolic': triage_form.bp_systolic.data,
                    'bp_diastolic': triage_form.bp_diastolic.data,
                    'heart_rate': triage_form.heart_rate.data,
                    'oxygen_saturation': triage_form.oxygen_saturation.data
                }
                urgency_level = calculate_urgency(symptoms, vital_signs)
                
                appointment = schedule_appointment(
                    patient_id=current_user.id,
                    department=form.department.data,
                    urgency_level=urgency_level,
                    symptoms=symptoms,
                    preferred_time=form.preferred_time.data
                )
                
                create_notification(
                    recipient_id=current_user.id,
                    recipient_type='patient',
                    message=f"Appointment booked for {form.preferred_time.data.strftime('%Y-%m-%d %H:%M')}",
                    link=url_for('patient.view_appointment', appointment_id=appointment.id)
                )
                
                flash('Appointment booked successfully!', 'success')
                return redirect(url_for('patient.dashboard'))
        
        return render_template('patient/book_appointment.html', 
                            form=form, 
                            triage_form=triage_form)

    @patient_bp.route('/appointments')
    @login_required
    def appointments():
        appointments = Appointment.query.filter_by(
            patient_id=current_user.id
        ).order_by(
            Appointment.scheduled_time.desc()
        ).all()
        
        return render_template('patient/appointments.html', 
                            appointments=appointments,
                            format_datetime=format_datetime)

    @patient_bp.route('/appointment/<int:appointment_id>')
    @login_required
    def view_appointment(appointment_id):
        appointment = Appointment.query.get_or_404(appointment_id)
        
        if appointment.patient_id != current_user.id:
            flash('You are not authorized to view this appointment', 'danger')
            return redirect(url_for('patient.dashboard'))
        
        return render_template('patient/appointment_details.html', 
                            appointment=appointment,
                            format_datetime=format_datetime)

    @patient_bp.route('/reschedule/<int:appointment_id>', methods=['GET', 'POST'])
    @login_required
    def reschedule_appointment(appointment_id):
        appointment = Appointment.query.get_or_404(appointment_id)
        
        if appointment.patient_id != current_user.id:
            flash('You are not authorized to reschedule this appointment', 'danger')
            return redirect(url_for('patient.dashboard'))
        
        form = RescheduleForm()
        
        if form.validate_on_submit():
            reschedule_util(appointment.id, form.new_time.data)
            
            flash('Appointment rescheduled successfully!', 'success')
            return redirect(url_for('patient.view_appointment', appointment_id=appointment.id))
        
        return render_template('patient/reschedule.html', 
                            form=form, 
                            appointment=appointment,
                            format_datetime=format_datetime)

    @patient_bp.route('/notifications')
    @login_required
    def notifications():
        notifications = Notification.query.filter_by(
            patient_id=current_user.id
        ).order_by(
            Notification.created_at.desc()
        ).all()
        
        # Mark notifications as read when viewed
        for notification in notifications:
            if not notification.is_read:
                notification.is_read = True
                db.session.commit()
        
        return render_template('patient/notifications.html', 
                            notifications=notifications,
                            format_datetime=format_datetime)

    return patient_bp