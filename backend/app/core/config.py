import os

# AWS SNS
SNS_REGION = os.getenv("AWS_REGION", "ap-south-1")
SNS_SENDER_ID = os.getenv("SNS_SENDER_ID", "BloodWarriors")
DATABASE_URL = "sqlite:///./bloodbridge.db"

# Matching Engine
DEFAULT_RADIUS_KM = 20          # common blood groups
RARE_RADIUS_KM = 200            # rare groups expand search
RARE_BLOOD_GROUPS = {"AB Negative", "B Negative", "O Negative"}
MIN_DONATION_GAP_DAYS = 90
BRIDGE_CYCLE_MONTHS = 4
DONORS_PER_BRIDGE = 10

# Blood compatibility matrix: patient_group -> [eligible donor groups]
COMPATIBILITY = {
    "A Positive":  ["A Positive", "A Negative", "O Positive", "O Negative"],
    "A Negative":  ["A Negative", "O Negative"],
    "B Positive":  ["B Positive", "B Negative", "O Positive", "O Negative"],
    "B Negative":  ["B Negative", "O Negative"],
    "AB Positive": ["A Positive", "A Negative", "B Positive", "B Negative",
                    "O Positive", "O Negative", "AB Positive", "AB Negative"],
    "AB Negative": ["A Negative", "B Negative", "O Negative", "AB Negative"],
    "O Positive":  ["O Positive", "O Negative"],
    "O Negative":  ["O Negative"],
}

# SNS message templates
TEMPLATE_SOFT = (
    "🩸 Blood Warriors Update\n\n"
    "Hello {name}, you are a preferred donor for a Thalassemia patient who may need blood soon.\n\n"
    "Would you be willing to donate if needed? Reply YES / LATER / NO"
)

TEMPLATE_URGENT = (
    "🚨 URGENT BLOOD REQUEST\n\n"
    "Hello {name}, a patient urgently needs {blood_group} blood near {location}.\n"
    "You are an eligible donor. Can you help?\n\n"
    "Reply YES / NO / CALL ME"
)