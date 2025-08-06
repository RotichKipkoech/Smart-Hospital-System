from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from extensions import db
from forms.staff_forms import StaffRegistrationForm, ResourceForm, EditStaffForm
from forms.patient_forms import EditPatientForm, PatientRegistrationForm
from werkzeug.security import generate_password_hash
from utils.helpers import format_datetime

def create_admin_blueprint():
    admin_bp = Blueprint('admin', __name__, url_prefix='/admin')
    
    # Late imports inside the blueprint creation function
    from models.user import User
    from models.patient import Patient
    from models.appointment import Appointment
    from models.resource import Resource
    from models.notification import Notification
    from utils.notifications import create_notification

    @admin_bp.route('/dashboard')
    @login_required
    def dashboard():
        if current_user.role != 'admin':
            flash('Access denied: Admin privileges required', 'danger')
            return redirect(url_for('staff.dashboard'))
        
        stats = {
            'total_patients': Patient.query.count(),
            'total_staff': User.query.count(),
            'total_appointments': Appointment.query.count(),
            'active_appointments': Appointment.query.filter_by(status='scheduled').count(),
            'available_resources': Resource.query.filter_by(current_status='available').count()
        }
        
        recent_notifications = Notification.query.order_by(
            Notification.created_at.desc()
        ).limit(5).all()

        recent_patients = Patient.query.order_by(
        Patient.created_at.desc()
    ).limit(5).all()
        
        return render_template('admin/dashboard.html', 
                            stats=stats,
                            notifications=recent_notifications,
                            recent_patients=recent_patients,
                            format_datetime=format_datetime)

    @admin_bp.route('/staff', methods=['GET', 'POST'])
    @login_required
    def manage_staff():
        if current_user.role != 'admin':
            flash('Access denied: Admin privileges required', 'danger')
            return redirect(url_for('staff.dashboard'))
        
        form = StaffRegistrationForm()
        
        if form.validate_on_submit():
            from werkzeug.security import generate_password_hash
            user = User(
                username=form.username.data,
                email=form.email.data,
                password_hash=generate_password_hash(form.password.data),
                role=form.role.data,
                first_name=form.first_name.data,
                last_name=form.last_name.data,
                department=form.department.data
            )
            
            db.session.add(user)
            db.session.commit()
            
            create_notification(
                recipient_id=user.id,
                recipient_type='staff',
                message="Your staff account has been created",
                link='staff.profile'
            )
            
            flash('Staff member added successfully!', 'success')
            return redirect(url_for('admin.manage_staff'))
        
        staff_members = User.query.order_by(User.role, User.last_name).all()
        return render_template('admin/staff.html', 
                            form=form, 
                            staff_members=staff_members,
                            format_datetime=format_datetime)
    
    @admin_bp.route('/staff/edit/<int:user_id>', methods=['GET', 'POST'])
    @login_required
    def edit_user(user_id):
        if current_user.role != 'admin':
            flash('Access denied: Admin privileges required', 'danger')
            return redirect(url_for('staff.dashboard'))

        user = User.query.get_or_404(user_id)
        form = EditStaffForm(obj=user)

        if form.validate_on_submit():
            user.username = form.username.data
            user.email = form.email.data
            user.phone = form.phone.data
            user.first_name = form.first_name.data
            user.last_name = form.last_name.data
            user.role = form.role.data
            user.department = form.department.data

            if form.password.data:
                user.password_hash = generate_password_hash(form.password.data)

            db.session.commit()
            flash('Staff user updated successfully.', 'success')
            return redirect(url_for('admin.manage_staff'))
        print(form.errors)

        return render_template('admin/edit_user.html', form=form, user=user)

    
    @admin_bp.route('/staff/delete/<int:user_id>', methods=['POST', 'GET'])
    @login_required
    def delete_user(user_id):
        if current_user.role != 'admin':
            flash('Access denied: Admin privileges required', 'danger')
            return redirect(url_for('staff.dashboard'))

        user = User.query.get_or_404(user_id)

        if user.role == 'admin':
            flash('Cannot delete another admin account.', 'danger')
            return redirect(url_for('admin.manage_staff'))

        db.session.delete(user)
        db.session.commit()

        flash(f'Staff member {user.first_name} {user.last_name} deleted successfully.', 'success')
        return redirect(url_for('admin.manage_staff'))


    @admin_bp.route('/patients', methods=['GET', 'POST'])
    @login_required
    def manage_patients():
        if current_user.role != 'admin':
            flash('Access denied: Admin privileges required', 'danger')
            return redirect(url_for('staff.dashboard'))
        
        search_query = request.args.get('search', '')
        
        if search_query:
            patients = Patient.query.filter(
                (Patient.first_name.contains(search_query)) |
                (Patient.last_name.contains(search_query)) |
                (Patient.email.contains(search_query)) |
                (Patient.phone.contains(search_query))
            ).order_by(Patient.last_name).all()
        else:
            patients = Patient.query.order_by(Patient.last_name).all()
            
        return render_template('admin/patients.html', 
                            patients=patients,
                            search_query=search_query)
    @admin_bp.route('/patient/<int:patient_id>')
    @login_required
    def view_patient(patient_id):
        if current_user.role != 'admin':
            flash('Access denied: Admin privileges required', 'danger')
            return redirect(url_for('staff.dashboard'))

        patient = Patient.query.get_or_404(patient_id)
        return render_template('admin/view_patient.html', patient=patient)
    
    @admin_bp.route('/patient/edit/<int:patient_id>', methods=['GET', 'POST'])
    @login_required
    def edit_patient(patient_id):
        patient = Patient.query.get_or_404(patient_id)

        form = EditPatientForm(obj=patient)

        if form.validate_on_submit():
            patient.first_name = form.first_name.data
            patient.last_name = form.last_name.data
            patient.email = form.email.data
            patient.phone = form.phone.data
            patient.address = form.address.data
            patient.date_of_birth = form.date_of_birth.data
            patient.insurance_provider = form.insurance_provider.data
            patient.insurance_number = form.insurance_number.data

            if form.password.data:
                patient.password_hash = generate_password_hash(form.password.data)

            db.session.commit()
            flash('Patient details updated successfully.', 'success')
            return redirect(url_for('admin.manage_patients'))

        if request.method == 'POST':
            flash('Failed to update patient. Please fix the errors below.', 'danger')
            print("Form errors:", form.errors)

        return render_template('admin/edit_patient.html', form=form, patient=patient)


    @admin_bp.route('/system_resources', methods=['GET', 'POST'])
    @login_required
    def system_resources():
        if current_user.role != 'admin':
            flash('Access denied: Admin privileges required', 'danger')
            return redirect(url_for('staff.dashboard'))
        
        form = ResourceForm()
        
        if form.validate_on_submit():
            resource = Resource(
                type=form.type.data,
                identifier=form.identifier.data,
                location=form.location.data,
                specialization=form.specialization.data,
                department=form.department.data,
                current_status='available'
            )
            
            db.session.add(resource)
            db.session.commit()
            
            flash('Resource added successfully!', 'success')
            return redirect(url_for('admin.system_resources'))
        
        resources = Resource.query.order_by(Resource.type, Resource.department).all()
        return render_template('admin/resources.html',
                            form=form,
                            resources=resources)

    @admin_bp.route('/appointments')
    @login_required
    def view_all_appointments():
        if current_user.role != 'admin':
            flash('Access denied: Admin privileges required', 'danger')
            return redirect(url_for('staff.dashboard'))
        
        appointments = Appointment.query.order_by(
            Appointment.scheduled_time.desc()
        ).all()
        
        return render_template('admin/appointments.html',
                            appointments=appointments,
                            format_datetime=format_datetime)

    @admin_bp.route('/reports')
    @login_required
    def generate_reports():
        if current_user.role != 'admin':
            flash('Access denied: Admin privileges required', 'danger')
            return redirect(url_for('staff.dashboard'))
        
        # Add report generation logic here
        return render_template('admin/reports.html')
    
    

    return admin_bp