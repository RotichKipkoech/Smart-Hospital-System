from flask import Flask, render_template, redirect, url_for, session
from flask_login import LoginManager, current_user
from config import Config
from extensions import db, migrate, login, socketio
from datetime import datetime

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login.init_app(app)
    @login.unauthorized_handler
    def unauthorized():
    # If role is in session, redirect accordingly
        role = session.get("role")
        if role == "admin":
            return redirect(url_for("admin.login"))
        elif role in ["doctor", "nurse", "receptionist"]:
            return redirect(url_for("staff.login"))
        elif role == "patient":
            return redirect(url_for("patient.login"))
    
    # Default fallback (guest access)
        return redirect(url_for("landing"))

    socketio.init_app(app)

    # Configure login manager
    # login.login_view = 'staff.login'
    login.login_message_category = 'info'

    # Import User and Patient models for loader
    from models.user import User
    from models.patient import Patient

    @login.user_loader
    def load_user(user_id):
        role = session.get('role')
        if role == 'patient':
            return Patient.query.get(int(user_id))
        else:
            return User.query.get(int(user_id))
        

    # Register blueprints, context processors, and error handlers
    register_blueprints(app)
    register_context_processors(app)
    register_error_handlers(app)

    # Initialize database tables
    with app.app_context():
        db.create_all()

    return app

def register_blueprints(app):
    """Register all application blueprints"""
    from routes.patient_routes import create_patient_blueprint
    from routes.staff_routes import create_staff_blueprint
    from routes.admin_routes import create_admin_blueprint
    from routes.kiosk_routes import create_kiosk_blueprint

    app.register_blueprint(create_patient_blueprint(), url_prefix='/patient')
    app.register_blueprint(create_staff_blueprint(), url_prefix='/staff')
    app.register_blueprint(create_admin_blueprint(), url_prefix='/admin')
    app.register_blueprint(create_kiosk_blueprint(), url_prefix='/kiosk')

def register_context_processors(app):
    """Register template context processors"""

    @app.context_processor
    def inject_current_year():
        return {'current_year': datetime.now().year}

    @app.context_processor
    def inject_system_name():
        return {'system_name': 'Hospital Management System'}

def register_error_handlers(app):
    """Register error handlers"""

    @app.errorhandler(404)
    def page_not_found(e):
        return render_template('errors/404.html'), 404

    @app.errorhandler(403)
    def forbidden(e):
        return render_template('errors/403.html'), 403

    @app.errorhandler(500)
    def internal_server_error(e):
        db.session.rollback()
        return render_template('errors/500.html'), 500

# Create application instance
app = create_app()

# Root route
from forms.patient_forms import PatientRegistrationForm

@app.route('/', methods=['GET', 'POST'])
def landing():
    form = PatientRegistrationForm()

    if current_user.is_authenticated:
        if current_user.__class__.__name__ == 'Patient':
            return redirect(url_for('patient.dashboard'))
        elif current_user.__class__.__name__ == 'User':
            if current_user.role == 'admin':
                return redirect(url_for('admin.dashboard'))
            else:
                return redirect(url_for('staff.dashboard'))

    if form.validate_on_submit():
        return redirect(url_for('patient.register'))

    return render_template('landing.html', form=form)

# Favicon route to prevent 404 errors
@app.route('/favicon.ico')
def favicon():
    return '', 404

# Shell context for Flask CLI
@app.shell_context_processor
def make_shell_context():
    from models.user import User
    from models.patient import Patient
    from models.appointment import Appointment
    from models.resource import Resource
    from models.notification import Notification

    return {
        'db': db,
        'User': User,
        'Patient': Patient,
        'Appointment': Appointment,
        'Resource': Resource,
        'Notification': Notification
    }

if __name__ == '__main__':
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)
