"""Policy questions with the document and facts a correct answer must contain (used by tests + calibration)."""
ANSWERABLE = [
    ("How many annual leave days do I get?", "01_HR_Leave_Policy.pdf", ["18"]),
    ("How many sick days do I get per year?", "01_HR_Leave_Policy.pdf", ["10"]),
    ("What is the carry-forward limit for annual leave?", "01_HR_Leave_Policy.pdf", ["5", "31 March"]),
    ("What is the minimum password length?", "04_IT_Password_and_Account_Security_Policy.pdf", ["14"]),
    ("What are the standard working hours?", "02_HR_Attendance_and_Working_Hours_Policy.pdf", ["9:30", "6:00"]),
    ("My VPN won't connect, what should I check?", "05_IT_VPN_and_Remote_Access_Policy.pdf", ["restart"]),
    ("My laptop was stolen, what do I do now?", "06_IT_Hardware_and_Asset_Management_Policy.pdf", ["immediately"]),
    ("I received a phishing email, what should I do?", "07_IT_Information_Security_and_Incident_Reporting_Policy.pdf", ["phishing"]),
    ("Can I work from home on Fridays?", "03_HR_Work_From_Home_and_Hybrid_Work_Policy.pdf", ["approv"]),
    ("How do I reset my password?", "04_IT_Password_and_Account_Security_Policy.pdf", ["reset"]),
]
UNANSWERABLE = [
    "What is my salary band?",
    "How many stock options do I get?",
    "Where can I park my car at the office?",
    "Is there a free cafeteria lunch?",
    "What is the capital of France?",
]
