from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify, session
from flask_login import login_required, current_user, login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash
from extensions import db
from forms.staff_forms import StaffLoginForm, ResourceForm, StaffProfileForm, AppointmentUpdateForm
from utils.helpers import format_datetime
from utils.notifications import create_notification
from datetime import datetime

def create_staff_blueprint():
    staff_bp = Blueprint('staff', __name__, url_prefix='/staff')
    
    # Late imports inside the blueprint creation function
    from models.user import User
    from models.appointment import Appointment
    from models.resource import Resource
    from models.notification import Notification
    from models.patient import Patient

    @staff_bp.route('/login', methods=['GET', 'POST'])
    def login(): 
        if current_user.is_authenticated:
            return redirect(url_for('staff.dashboard'))
    
        form = StaffLoginForm()
        if form.validate_on_submit():
            logout_user()
            session.clear()
            user = User.query.filter_by(username=form.username.data).first()
        
            if user and check_password_hash(user.password_hash, form.password.data):
                if user.role not in ['doctor', 'nurse', 'receptionist', 'admin']:
                    flash('Access denied: Only staff can log in here.', 'danger')
                    return redirect(url_for('staff.login'))
                
                login_user(user)
                session["role"] = user.role
                user.last_login = datetime.utcnow()
                db.session.commit()
                

                next_page = request.args.get('next')
                return redirect(next_page or url_for('staff.dashboard'))
        
            flash('Invalid username or password', 'danger')
        else:
            print("Form errors:", form.errors)
    
        return render_template('staff/login.html', form=form)


    @staff_bp.route('/logout')
    @login_required
    def logout():
        logout_user()
        session.pop("role", None)
        return redirect(url_for('staff.login'))

    @staff_bp.route('/dashboard')
    @login_required
    def dashboard():
        today = datetime.today().date()
        
        if current_user.role == 'doctor':
            appointments = Appointment.query.filter(
                Appointment.assigned_doctor_id == current_user.id,
                Appointment.status == 'scheduled',
                db.func.date(Appointment.scheduled_time) == today
            ).order_by(
                Appointment.scheduled_time.asc()
            ).limit(5).all()
        else:
            appointments = []
        
        notifications = Notification.query.filter_by(
            user_id=current_user.id,
            is_read=False
        ).order_by(
            Notification.created_at.desc()
        ).limit(5).all()
        
        resources = Resource.query.filter_by(
            department=current_user.department,
            current_status='available'
        ).limit(5).all()
        
        return render_template('staff/dashboard.html', 
                            appointments=appointments,
                            notifications=notifications,
                            resources=resources,
                            format_datetime=format_datetime)

    @staff_bp.route('/profile', methods=['GET', 'POST'])
    @login_required
    def profile():
        form = StaffProfileForm(obj=current_user)
        
        if form.validate_on_submit():
            # Handle password change if current password is provided
            if form.current_password.data:
                if not check_password_hash(current_user.password_hash, form.current_password.data):
                    flash('Current password is incorrect', 'danger')
                    return redirect(url_for('staff.profile'))
                
                if form.new_password.data:
                    current_user.password_hash = generate_password_hash(form.new_password.data)
            
            # Update profile information
            current_user.username = form.username.data
            current_user.email = form.email.data
            current_user.first_name = form.first_name.data
            current_user.last_name = form.last_name.data
            current_user.phone = form.phone.data
            
            db.session.commit()
            flash('Profile updated successfully!', 'success')
            return redirect(url_for('staff.profile'))
        
        return render_template('staff/profile.html', form=form)

    @staff_bp.route('/appointments')
    @login_required
    def appointments():
        query = Appointment.query
        
        if current_user.role == 'doctor':
            query = query.filter_by(assigned_doctor_id=current_user.id)
        elif current_user.role in ['nurse', 'receptionist']:
            query = query.filter_by(department=current_user.department)
        
        search = request.args.get('search')
        if search:
            query = query.join(Patient).filter(
                (Patient.first_name.contains(search)) |
                (Patient.last_name.contains(search)) |
                (Appointment.department.contains(search))
            )
        # Status filter
        status_filter = request.args.get('status', 'all')
        if status_filter != 'all':
            query = query.filter_by(status=status_filter)
        
        appointments = query.order_by(
            Appointment.scheduled_time.asc()
        ).all()
        
        return render_template('staff/appointments.html', 
                            appointments=appointments,
                            format_datetime=format_datetime,
                            search_query=search,
                            status_filter=status_filter,)

    @staff_bp.route('/appointment/<int:appointment_id>', methods=['GET', 'POST'])
    @login_required
    def view_appointment(appointment_id):
        appointment = Appointment.query.get_or_404(appointment_id)

        # Authorization check
        if (current_user.role == 'doctor' and appointment.assigned_doctor_id != current_user.id) or \
        (current_user.role in ['nurse', 'receptionist'] and appointment.department != current_user.department):
            flash('You are not authorized to view this appointment', 'danger')
            return redirect(url_for('staff.dashboard'))

        doctors = User.query.filter_by(role='doctor', department=appointment.department).all()
        rooms = Resource.query.filter_by(type='room', department=appointment.department).all()

        form = AppointmentUpdateForm()

    # Populate dropdowns
        form.doctor_id.choices = [(doc.id, f"{doc.first_name} {doc.last_name}") for doc in doctors]
        form.room_id.choices = [(room.id, room.identifier) for room in rooms]

        # Handle POST
        if request.method == 'POST' and form.validate_on_submit():
            appointment.assigned_doctor_id = form.doctor_id.data
            appointment.assigned_room_id = form.room_id.data
            appointment.status = form.status.data

            # New fields for doctor to fill
            appointment.actual_start = form.actual_start.data
            appointment.actual_end = form.actual_end.data
            appointment.diagnosis = form.diagnosis.data
            appointment.treatment_notes = form.treatment_notes.data
            appointment.prescribed_medication = form.prescribed_medication.data

            db.session.commit()

            # Notify patient
            create_notification(
                recipient_id=appointment.patient_id,
                recipient_type='patient',
                message=f"Your appointment status changed to {appointment.status}",
                link='patient.view_appointment',
                link_args={'appointment_id': appointment.id}
            )

            flash('Appointment updated successfully!', 'success')
            return redirect(url_for('staff.view_appointment', appointment_id=appointment.id))

        # Pre-fill form on GET
        if request.method == 'GET':
            form.doctor_id.data = appointment.assigned_doctor_id
            form.room_id.data = appointment.assigned_room_id
            form.status.data = appointment.status

            form.actual_start.data = appointment.actual_start
            form.actual_end.data = appointment.actual_end
            form.diagnosis.data = appointment.diagnosis
            form.treatment_notes.data = appointment.treatment_notes
            form.prescribed_medication.data = appointment.prescribed_medication

        return render_template('staff/appointment_details.html',
                           appointment=appointment,
                           doctors=doctors,
                           rooms=rooms,
                           form=form,
                           format_datetime=format_datetime)


    @staff_bp.route('/resources', methods=['GET', 'POST'])
    @login_required
    def manage_resources():
        form = ResourceForm()
        form.department.data = current_user.department
        
        if form.validate_on_submit():
            resource = Resource(
                type=form.type.data,
                identifier=form.identifier.data,
                location=form.location.data,
                specialization=form.specialization.data,
                department=current_user.department,
                current_status='available'
            )
            
            db.session.add(resource)
            db.session.commit()
            flash('Resource added successfully!', 'success')
            return redirect(url_for('staff.manage_resources'))
        
        resources = Resource.query.filter_by(
            department=current_user.department
        ).order_by(
            Resource.type, Resource.identifier
        ).all()
        
        return render_template('staff/resources.html',
                            form=form,
                            resources=resources)

    @staff_bp.route('/notifications')
    @login_required
    def notifications():
        notifications = Notification.query.filter_by(
            user_id=current_user.id
        ).order_by(
            Notification.created_at.desc()
        ).all()
        
        unread_ids = [n.id for n in notifications if not n.is_read]
        if unread_ids:
            Notification.query.filter(Notification.id.in_(unread_ids)).update(
                {'is_read': True},
                synchronize_session=False
            )
            db.session.commit()
        
        return render_template('staff/notifications.html',
                            notifications=notifications,
                            format_datetime=format_datetime)

    @staff_bp.route('/api/appointments')
    @login_required
    def api_appointments():
        appointments = Appointment.query.filter(
            Appointment.department == current_user.department
        ).all()
        
        return jsonify([{
            'id': a.id,
            'title': f"{a.patient.full_name} - {a.department}",
            'start': a.scheduled_time.isoformat(),
            'status': a.status,
            'doctor': a.doctor.full_name if a.doctor else None
        } for a in appointments])

    return staff_bp