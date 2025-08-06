def calculate_urgency(symptoms, vital_signs=None):
    """
    Calculate urgency level from 1 (least urgent) to 5 (most urgent)
    based on symptoms and vital signs.
    """
    if vital_signs is None:
        vital_signs = {}
    
    score = 0
    
    # Critical symptoms
    critical_symptoms = [
        'chest pain', 'difficulty breathing', 'severe bleeding',
        'loss of consciousness', 'severe pain', 'stroke symptoms'
    ]
    
    for symptom in critical_symptoms:
        if symptom in symptoms.lower():
            score += 3
    
    # Vital signs evaluation
    if vital_signs:
        # Blood pressure
        systolic = vital_signs.get('bp_systolic', 0)
        diastolic = vital_signs.get('bp_diastolic', 0)
        
        if systolic > 180 or diastolic > 120:  # Hypertensive crisis
            score += 2
        elif systolic < 90 or diastolic < 60:  # Hypotension
            score += 2
        
        # Heart rate
        heart_rate = vital_signs.get('heart_rate', 0)
        if heart_rate > 120 or heart_rate < 50:  # Tachycardia or bradycardia
            score += 1
        
        # Oxygen saturation
        oxygen = vital_signs.get('oxygen_saturation', 0)
        if oxygen < 92:  # Hypoxia
            score += 2
    
    # Ensure score is between 1 and 5
    return min(max(score, 1), 5)