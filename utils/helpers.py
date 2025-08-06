from datetime import datetime

def format_datetime(value, format='medium'):
    """Format a datetime object for display"""
    if format == 'full':
        format = "%A, %B %d, %Y at %I:%M %p"
    elif format == 'medium':
        format = "%b %d, %Y %I:%M %p"
    return value.strftime(format)

def calculate_age(birthdate):
    """Calculate age from birthdate"""
    today = datetime.today()
    return today.year - birthdate.year - ((today.month, today.day) < (birthdate.month, birthdate.day))