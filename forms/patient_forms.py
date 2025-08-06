from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, DateField, TextAreaField, SelectField, SubmitField
from wtforms.validators import DataRequired, Email, Length, EqualTo, Optional

class PatientRegistrationForm(FlaskForm):
    first_name = StringField('First Name', validators=[DataRequired()])
    last_name = StringField('Last Name', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    phone = StringField('Phone', validators=[DataRequired()])
    password = PasswordField('Password', validators=[
        DataRequired(),
        Length(min=6),
        EqualTo('confirm_password', message='Passwords must match')
    ])
    confirm_password = PasswordField('Confirm Password')
    date_of_birth = DateField('Date of Birth', validators=[DataRequired()])
    address = TextAreaField('Address', validators=[DataRequired()])
    insurance_provider = StringField('Insurance Provider')
    insurance_number = StringField('Insurance Number')
    submit = SubmitField('Register')

class PatientLoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

class PatientProfileForm(FlaskForm):
    first_name = StringField('First Name', validators=[DataRequired()])
    last_name = StringField('Last Name', validators=[DataRequired()])
    phone = StringField('Phone', validators=[DataRequired()])
    address = TextAreaField('Address', validators=[DataRequired()])
    insurance_provider = StringField('Insurance Provider')
    insurance_number = StringField('Insurance Number')
    submit = SubmitField('Update Profile')

class EditPatientForm(FlaskForm):
    first_name = StringField('First Name', validators=[DataRequired()])
    last_name = StringField('Last Name', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    phone = StringField('Phone', validators=[DataRequired()])
    date_of_birth = DateField('Date of Birth', validators=[DataRequired()])
    address = TextAreaField('Address', validators=[DataRequired()])
    insurance_provider = StringField('Insurance Provider')
    insurance_number = StringField('Insurance Number')
    password = PasswordField('New Password (Optional)', validators=[Optional(), Length(min=6)])
    submit = SubmitField('Update')
