from flask_wtf import FlaskForm
from wtforms import StringField, DateTimeField, TextAreaField, SelectField, IntegerField, SubmitField, DateTimeField, DateTimeLocalField
from wtforms.validators import DataRequired, Optional

class AppointmentForm(FlaskForm):
    reason = StringField('Reason for Visit', validators=[DataRequired()])
    department = SelectField('Department', choices=[
        ('cardiology', 'Cardiology'),
        ('neurology', 'Neurology'),
        ('orthopedics', 'Orthopedics'),
        ('pediatrics', 'Pediatrics')
    ], validators=[DataRequired()])
    preferred_time = DateTimeField('Preferred Time', format='%Y-%m-%dT%H:%M', validators=[DataRequired()])
    notes = TextAreaField('Additional Notes')
    submit = SubmitField('Book Appointment')

class TriageForm(FlaskForm):
    symptoms = TextAreaField('Symptoms', validators=[DataRequired()])
    bp_systolic = IntegerField('Blood Pressure (Systolic)')
    bp_diastolic = IntegerField('Blood Pressure (Diastolic)')
    heart_rate = IntegerField('Heart Rate')
    oxygen_saturation = IntegerField('Oxygen Saturation')
    submit = SubmitField('Submit')

class RescheduleForm(FlaskForm):
    new_time = DateTimeLocalField('New Appointment Time', format='%Y-%m-%dT%H:%M', validators=[DataRequired()], render_kw={"class": "form-control"})
    submit = SubmitField('Reschedule Appointment')

