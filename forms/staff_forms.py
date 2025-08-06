from flask_wtf import FlaskForm
from wtforms import StringField, DateTimeField, IntegerField, PasswordField, SelectField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, Email, Length, EqualTo, NumberRange, InputRequired, Optional

class StaffLoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

class StaffRegistrationForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    phone = IntegerField('Phone Number', validators=[
    InputRequired(),
    NumberRange(min=1000000000, max=9999999999, message="Enter a valid 10-digit phone number")
])

    password = PasswordField('Password', validators=[
        DataRequired(),
        Length(min=6),
        EqualTo('confirm_password', message='Passwords must match')
    ])
    confirm_password = PasswordField('Confirm Password')
    first_name = StringField('First Name', validators=[DataRequired()])
    last_name = StringField('Last Name', validators=[DataRequired()])
    role = SelectField('Role', choices=[
        ('doctor', 'Doctor'),
        ('nurse', 'Nurse'),
        ('receptionist', 'Receptionist'),
        ('admin', 'Administrator')
    ], validators=[DataRequired()])
    department = SelectField('Department', choices=[
        ('cardiology', 'Cardiology'),
        ('neurology', 'Neurology'),
        ('orthopedics', 'Orthopedics'),
        ('pediatrics', 'Pediatrics'),
        ('admin', 'Administrator')
    ], validators=[DataRequired()])
    submit = SubmitField('Register') 
    

class StaffProfileForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    current_password = PasswordField('Current Password')
    new_password = PasswordField('New Password', validators=[
        Length(min=6),
        EqualTo('confirm_password', message='Passwords must match')
    ])
    confirm_password = PasswordField('Confirm New Password')
    first_name = StringField('First Name', validators=[DataRequired()])
    last_name = StringField('Last Name', validators=[DataRequired()])
    phone = StringField('Phone Number')
    bio = TextAreaField('Bio')

    submit = SubmitField('Update Profile')  # ✅ Add this line


class ResourceForm(FlaskForm):
    type = SelectField('Type', choices=[
        ('room', 'Room'),
        ('equipment', 'Equipment'),
        ('vehicle', 'Vehicle')
    ], validators=[DataRequired()])
    identifier = StringField('Identifier', validators=[DataRequired()])
    location = StringField('Location', validators=[DataRequired()])
    specialization = StringField('Specialization')
    department = SelectField('Department', choices=[
        ('cardiology', 'Cardiology'),
        ('neurology', 'Neurology'),
        ('orthopedics', 'Orthopedics'),
        ('pediatrics', 'Pediatrics'),
        ('admin', 'Administrator')
    ], validators=[DataRequired()])
    submit = SubmitField('Save Resource')

class EditStaffForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    phone = IntegerField('Phone Number', validators=[
        InputRequired(),
        NumberRange(min=1000000000, max=9999999999, message="Enter a valid 10-digit phone number")
    ])
    first_name = StringField('First Name', validators=[DataRequired()])
    last_name = StringField('Last Name', validators=[DataRequired()])
    role = SelectField('Role', choices=[
        ('doctor', 'Doctor'),
        ('nurse', 'Nurse'),
        ('receptionist', 'Receptionist'),
        ('admin', 'Administrator')
    ], validators=[DataRequired()])
    department = SelectField('Department', choices=[
        ('cardiology', 'Cardiology'),
        ('neurology', 'Neurology'),
        ('orthopedics', 'Orthopedics'),
        ('pediatrics', 'Pediatrics'),
        ('admin', 'Administrator')
    ], validators=[DataRequired()])
    
    # Optional password field
    password = PasswordField('New Password (Optional)', validators=[ Optional(),
        Length(min=6, message='Password must be at least 6 characters long.'),
    ])
    
    submit = SubmitField('Update Staff')


class AppointmentUpdateForm(FlaskForm):
    doctor_id = SelectField('Assign Doctor', coerce=int, validators=[DataRequired()])
    room_id = SelectField('Assign Room', coerce=int, validators=[DataRequired()])
    status = SelectField('Status', choices=[
        ('scheduled', 'Scheduled'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled')
    ], validators=[DataRequired()])
    

    # New doctor-specific fields
    actual_start = DateTimeField('Actual Start Time', format='%Y-%m-%dT%H:%M', validators=[Optional()])
    actual_end = DateTimeField('Actual End Time', format='%Y-%m-%dT%H:%M', validators=[Optional()])
    diagnosis = TextAreaField('Diagnosis', validators=[Optional()])
    treatment_notes = TextAreaField('Treatment Notes', validators=[Optional()])
    prescribed_medication = TextAreaField('Prescribed Medication', validators=[Optional()])

    submit = SubmitField('Update Appointment')

