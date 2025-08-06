from extensions import db
from datetime import datetime, timedelta

def generate_medical_record_number(department):
    from models.patient import Patient
    # Extract initials from department name
    initials = ''.join(word[0].upper() for word in department.strip().split())
    # Count how many MRNs start with those initials
    count = (
        db.session.execute(
            db.select(db.func.count()).select_from(Patient).filter(
                Patient.medical_record_number.startswith(initials)
            )
        ).scalar_one()
    )
    return f"{initials}{str(count + 1).zfill(4)}"  # e.g., CD0001

def schedule_appointment(patient_id, department, urgency_level, symptoms, preferred_time):
    from models.appointment import Appointment  # Late import
    from models.resource import Resource
    from models.user import User
    from models.patient import Patient

    # Find doctor in department
    doctor = User.query.filter_by(role='doctor', department=department).first()
    doctor_id = doctor.id if doctor else None

    # Optionally assign a room
    room = Resource.query.filter_by(type='room', department=department).first()
    room_id = room.id if room else None

    # Fetch patient and update details if needed
    patient = Patient.query.get(patient_id)
    if patient:
        if not patient.medical_record_number:
            patient.medical_record_number = generate_medical_record_number(department)
        if not patient.doctor_id and doctor_id:
            patient.doctor_id = doctor_id
        db.session.add(patient)  # Ensure update is staged

    # Create appointment
    appointment = Appointment(
        patient_id=patient_id,
        department=department,
        scheduled_time=preferred_time,
        urgency_level=urgency_level,
        symptoms=symptoms,
        status='scheduled',
        assigned_doctor_id=doctor_id,
        assigned_room_id=room_id,
        created_by=doctor_id
    )

    db.session.add(appointment)
    db.session.commit()

    return appointment

def reschedule_appointment(appointment_id, new_time):
    from models.appointment import Appointment
    
    appointment = Appointment.query.get(appointment_id)
    if not appointment:
        raise ValueError(f"No appointment found with ID {appointment_id}")

    appointment.scheduled_time = new_time
    appointment.updated_at = datetime.utcnow()
    db.session.commit()

    return appointment
