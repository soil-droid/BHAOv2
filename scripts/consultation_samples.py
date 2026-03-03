"""
Clinical consultation sample generator for BharatHealth Agentic Orchestrator.

Generates sample consultation texts in Hindi, Marathi, and English
covering various medical scenarios.
"""

import json
from typing import List, Dict, Any
from pathlib import Path


def get_consultation_samples() -> List[Dict[str, Any]]:
    """
    Generate sample clinical consultation texts in multiple languages.
    
    Returns:
        List of consultation sample dictionaries
    """
    
    consultations = [
        # Sample 1: Hindi - Fever and Cough
        {
            "consultation_id": "consult_001",
            "language": "hi-IN",
            "scenario": "Upper Respiratory Infection",
            "transcript": """डॉक्टर: नमस्ते, आपको क्या तकलीफ है?

मरीज: डॉक्टर साहब, मुझे तीन दिन से बुखार और खांसी है।

डॉक्टर: बुखार कितना है?

मरीज: 101 डिग्री के आसपास रहता है। रात को ज्यादा बढ़ जाता है।

डॉक्टर: खांसी में कफ आता है?

मरीज: हां, थोड़ा पीला कफ आता है। गले में भी दर्द है।

डॉक्टर: ठीक है। सांस लेने में कोई दिक्कत तो नहीं?

मरीज: नहीं, सांस तो ठीक है। बस थकान बहुत लगती है।

डॉक्टर: आपको अपर रेस्पिरेटरी इन्फेक्शन है। मैं आपको पैरासिटामोल और एंटीबायोटिक दे रहा हूं। गर्म पानी पीते रहें और आराम करें। तीन दिन बाद फिर आना अगर ठीक नहीं हुए तो।

मरीज: धन्यवाद डॉक्टर साहब।""",
            "clinical_summary": "Patient presents with fever (101°F) and productive cough with yellow sputum for 3 days. Sore throat present. No breathing difficulty. Diagnosis: Upper respiratory tract infection.",
            "symptoms": ["fever", "cough", "sore throat", "fatigue", "yellow sputum"],
            "diagnosis": ["Upper respiratory tract infection"],
            "treatment_plan": "Paracetamol for fever, antibiotic therapy, warm fluids, rest. Follow-up in 3 days if symptoms persist.",
            "medications": [
                {"name": "Paracetamol", "dosage": "500mg", "frequency": "Three times daily", "duration": "5 days"},
                {"name": "Azithromycin", "dosage": "500mg", "frequency": "Once daily", "duration": "3 days"}
            ],
            "icd10_codes": ["J06.9", "R50.9", "R05"]
        },
        
        # Sample 2: Marathi - Diabetes Follow-up
        {
            "consultation_id": "consult_002",
            "language": "mr-IN",
            "scenario": "Type 2 Diabetes Follow-up",
            "transcript": """डॉक्टर: नमस्कार, कसे आहात?

रुग्ण: नमस्कार डॉक्टर. मी ठीक आहे.

डॉक्टर: तुमची साखर तपासली का?

रुग्ण: हो, आज सकाळी तपासली. उपाशी पोटी 145 होती.

डॉक्टर: औषध नियमित घेत आहात का?

रुग्ण: हो डॉक्टर, रोज सकाळी मेटफॉर्मिन घेतो. पण कधी कधी विसरतो.

डॉक्टर: औषध नियमित घेणे फार महत्वाचे आहे. तुमचे वजन कसे आहे?

रुग्ण: वजन थोडे वाढले आहे. आता 78 किलो आहे.

डॉक्टर: व्यायाम करता का?

रुग्ण: नाही डॉक्टर, वेळ मिळत नाही.

डॉक्टर: तुम्हाला रोज किमान 30 मिनिटे चालायला हवे. आणि गोड खाणे कमी करा. मी तुमची औषधे वाढवत आहे. आता मेटफॉर्मिन सकाळी आणि संध्याकाळी घ्या. एक महिन्यानंतर पुन्हा या.

रुग्ण: ठीक आहे डॉक्टर. धन्यवाद.""",
            "clinical_summary": "Type 2 diabetes mellitus patient follow-up. Fasting blood sugar 145 mg/dL. Patient reports occasional medication non-compliance. Weight increased to 78 kg. No regular exercise. Medication adjustment needed.",
            "symptoms": ["elevated blood sugar", "weight gain"],
            "diagnosis": ["Type 2 diabetes mellitus with hyperglycemia"],
            "treatment_plan": "Increase Metformin to twice daily. Recommend 30 minutes daily walking. Reduce sugar intake. Follow-up in 1 month.",
            "medications": [
                {"name": "Metformin", "dosage": "500mg", "frequency": "Twice daily (morning and evening)", "duration": "Ongoing"}
            ],
            "icd10_codes": ["E11.65", "E66.9"]
        },
        
        # Sample 3: English - Hypertension
        {
            "consultation_id": "consult_003",
            "language": "en-IN",
            "scenario": "Hypertension Management",
            "transcript": """Doctor: Good morning. How are you feeling today?

Patient: Good morning, Doctor. I've been having headaches for the past week.

Doctor: I see. Let me check your blood pressure first.

Patient: Sure.

Doctor: Your blood pressure is 160 over 95. That's quite high. Have you been taking your medication regularly?

Patient: Yes, Doctor. I take it every morning.

Doctor: Are you experiencing any other symptoms? Dizziness, chest pain, or shortness of breath?

Patient: Sometimes I feel dizzy when I stand up quickly. No chest pain though.

Doctor: How is your stress level? Any changes in your work or personal life?

Patient: Work has been very stressful lately. Long hours and tight deadlines.

Doctor: I understand. Stress can significantly affect blood pressure. I'm going to adjust your medication and add a second blood pressure medicine. It's important that you also work on stress management. Try to get regular exercise, even just 30 minutes of walking daily. Reduce salt in your diet and avoid processed foods.

Patient: Okay, Doctor. Should I come back for a follow-up?

Doctor: Yes, please come back in two weeks so we can monitor your blood pressure. If you experience severe headache, chest pain, or vision changes, come to the emergency room immediately.

Patient: Thank you, Doctor.""",
            "clinical_summary": "Patient with hypertension presenting with headaches for 1 week. BP 160/95 mmHg. Reports medication compliance. Experiencing orthostatic dizziness. High work stress identified as contributing factor.",
            "symptoms": ["headache", "dizziness", "elevated blood pressure"],
            "diagnosis": ["Essential hypertension"],
            "treatment_plan": "Adjust antihypertensive medication, add second agent. Stress management counseling. Lifestyle modifications: regular exercise, low-salt diet. Follow-up in 2 weeks.",
            "medications": [
                {"name": "Amlodipine", "dosage": "5mg", "frequency": "Once daily", "duration": "Ongoing"},
                {"name": "Losartan", "dosage": "50mg", "frequency": "Once daily", "duration": "Ongoing"}
            ],
            "icd10_codes": ["I10", "R51", "R42"]
        },
        
        # Sample 4: Hindi - Gastritis
        {
            "consultation_id": "consult_004",
            "language": "hi-IN",
            "scenario": "Acute Gastritis",
            "transcript": """डॉक्टर: क्या समस्या है?

मरीज: डॉक्टर, पेट में बहुत जलन हो रही है। खाना खाने के बाद और भी ज्यादा होती है।

डॉक्टर: यह कब से हो रहा है?

मरीज: पिछले पांच दिन से। कल रात तो उल्टी भी हो गई।

डॉक्टर: खाने में क्या खाते हैं? मसालेदार खाना खाते हैं?

मरीज: हां, मुझे मसालेदार खाना बहुत पसंद है। बाहर का खाना भी खाता हूं।

डॉक्टर: शराब या सिगरेट पीते हैं?

मरीज: सिगरेट पीता हूं, दिन में 5-6।

डॉक्टर: पेट में दर्द कहां है?

मरीज: ऊपर के हिस्से में, बीच में।

डॉक्टर: आपको गैस्ट्राइटिस है। पेट में एसिड ज्यादा बन रहा है। मैं आपको एसिडिटी की दवा दे रहा हूं। मसालेदार और तला हुआ खाना बिल्कुल बंद करें। छोटे-छोटे मील खाएं। सिगरेट भी छोड़नी पड़ेगी। अगर एक हफ्ते में ठीक नहीं हुए तो एंडोस्कोपी करानी पड़ेगी।

मरीज: ठीक है डॉक्टर।""",
            "clinical_summary": "Patient presents with epigastric burning sensation for 5 days, worse after meals. Vomiting episode yesterday. Consumes spicy food and smokes 5-6 cigarettes daily. Epigastric tenderness on examination.",
            "symptoms": ["epigastric burning", "vomiting", "abdominal pain"],
            "diagnosis": ["Acute gastritis"],
            "treatment_plan": "Proton pump inhibitor therapy. Dietary modifications: avoid spicy and fried foods, small frequent meals. Smoking cessation advised. Endoscopy if no improvement in 1 week.",
            "medications": [
                {"name": "Pantoprazole", "dosage": "40mg", "frequency": "Once daily before breakfast", "duration": "4 weeks"},
                {"name": "Sucralfate", "dosage": "1g", "frequency": "Three times daily before meals", "duration": "2 weeks"}
            ],
            "icd10_codes": ["K29.70", "R11.10", "R10.9"]
        },
        
        # Sample 5: English - Anxiety Disorder
        {
            "consultation_id": "consult_005",
            "language": "en-IN",
            "scenario": "Anxiety Disorder",
            "transcript": """Doctor: Hello, what brings you here today?

Patient: Doctor, I've been feeling very anxious lately. My heart races, I can't sleep properly, and I worry about everything.

Doctor: How long have you been experiencing these symptoms?

Patient: About two months now. It's getting worse.

Doctor: Can you describe what happens when you feel anxious?

Patient: My heart starts beating very fast, I feel like I can't breathe properly, my hands shake, and I sweat a lot. Sometimes I feel like something terrible is going to happen.

Doctor: Do these episodes come suddenly or are they triggered by something specific?

Patient: Sometimes they come out of nowhere, especially at night. But also when I have to speak in meetings at work or when I'm in crowded places.

Doctor: Have you experienced any major life changes or stressful events recently?

Patient: Yes, I got a promotion three months ago. More responsibilities, more pressure. And my father was hospitalized last month.

Doctor: I understand. It sounds like you're experiencing anxiety disorder, possibly with panic attacks. Have you had any thoughts of harming yourself?

Patient: No, nothing like that.

Doctor: That's good. I'm going to start you on a low dose of anti-anxiety medication and I strongly recommend you see a counselor for cognitive behavioral therapy. This combination works very well. Also, try relaxation techniques like deep breathing and meditation. Avoid caffeine and get regular exercise.

Patient: Will I need to take medication forever?

Doctor: Not necessarily. We'll start with medication to help manage your symptoms, and therapy will give you tools to cope with anxiety. Many patients are able to reduce or stop medication after several months of treatment. Let's review your progress in four weeks.

Patient: Thank you, Doctor.""",
            "clinical_summary": "Patient presents with anxiety symptoms for 2 months: palpitations, insomnia, excessive worry, tremors, sweating. Panic attacks triggered by work situations and crowds. Recent stressors: job promotion and father's hospitalization. No suicidal ideation.",
            "symptoms": ["anxiety", "palpitations", "insomnia", "tremors", "sweating", "panic attacks"],
            "diagnosis": ["Anxiety disorder with panic attacks"],
            "treatment_plan": "Start low-dose anti-anxiety medication. Refer for cognitive behavioral therapy. Recommend relaxation techniques, avoid caffeine, regular exercise. Follow-up in 4 weeks.",
            "medications": [
                {"name": "Escitalopram", "dosage": "5mg", "frequency": "Once daily", "duration": "Start low, may increase"},
                {"name": "Clonazepam", "dosage": "0.25mg", "frequency": "As needed for acute anxiety", "duration": "Short-term use only"}
            ],
            "icd10_codes": ["F41.9", "G47.00"]
        }
    ]
    
    return consultations


def save_consultations_to_file(consultations: List[Dict[str, Any]], output_path: str):
    """
    Save consultation samples to JSON file.
    
    Args:
        consultations: List of consultation dictionaries
        output_path: Path to output JSON file
    """
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(consultations, f, indent=2, ensure_ascii=False)
    
    print(f"✓ Generated {len(consultations)} consultation samples -> {output_path}")


if __name__ == "__main__":
    # Generate consultation samples
    consultations = get_consultation_samples()
    save_consultations_to_file(consultations, "data/seed/consultations.json")
    
    print("\nConsultation scenarios:")
    for consult in consultations:
        print(f"  - {consult['consultation_id']}: {consult['scenario']} ({consult['language']})")
