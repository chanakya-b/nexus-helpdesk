"""Generate the seven synthetic Northstar policy PDFs deterministically with reportlab.

Usage: python scripts/generate_policies.py
Output: data/policies/*.pdf  (byte-identical across runs: reportlab invariant mode)

All content is fictional demonstration material. Note: no policy covers salary,
stock options or office parking (deliberate gap, used to test "not found" behaviour).
"""
from __future__ import annotations

import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

OUT_DIR = Path(__file__).resolve().parent.parent / "data" / "policies"
HEADER = "Northstar Technologies (Fictional Demo Company) | Demonstration policy, not for real-world reliance"
NOTICE = (
    "This is a fictional document created for demonstration purposes. Northstar Technologies "
    "does not exist and nothing in this document should be relied on in the real world."
)

# Block types: str = paragraph, ("ol", [..]) numbered list, ("ul", [..]) bullet list.
POLICIES = [
    {
        "file": "01_HR_Leave_Policy.pdf",
        "id": "HR-POL-001",
        "title": "Leave Policy",
        "owner": "People Operations",
        "sections": [
            ("Scope", [
                "This policy applies to all permanent employees of Northstar Technologies. It explains how annual leave and "
                "sick leave are earned, requested, carried forward and recorded, so that employees and managers share a "
                "common understanding of what to expect.",
                "Contractors and interns follow the terms of their individual agreements. Where this policy and a "
                "statutory requirement differ, the statutory requirement prevails.",
            ]),
            ("Annual leave entitlement", [
                "Each employee receives 18 annual leave days per leave year. Annual leave is credited at 1.5 days per month, "
                "so the balance builds up steadily through the year rather than being available in full on 1 January.",
                "Annual leave is meant for rest, travel and personal commitments. Employees are encouraged to take leave "
                "regularly instead of saving it all for the end of the year.",
                "Employees must request annual leave at least 5 working days ahead of the first day of leave. Requests are "
                "made in the leave system and are approved by the employee's line manager. Shorter notice may be accepted "
                "for urgent personal reasons at the manager's discretion.",
                "Managers aim to answer a leave request promptly and should explain a refusal. A manager may decline or "
                "reschedule leave when essential business needs cannot otherwise be covered.",
            ]),
            ("Sick leave", [
                "Each employee receives 10 sick days per leave year. Sick leave is for the employee's own illness or injury "
                "and for medical appointments that cannot be scheduled outside working hours.",
                "Sick leave does not carry forward into the next leave year, and unused sick days are not paid out when "
                "the leave year ends or when employment ends.",
                "Employees should inform their manager before the start of their working day, or as soon as reasonably "
                "possible. Medical documentation may be requested after more than 2 consecutive working days of sick leave.",
            ]),
            ("Carry-forward of annual leave", [
                "An employee may carry forward up to 5 unused annual leave days into the next leave year. Carried-forward "
                "days must be used by 31 March of the new leave year or they expire.",
                "Annual leave above the carry-forward limit is not carried over. Employees should plan their leave during "
                "the year so that they do not lose entitlement. People Operations does not extend the 31 March deadline "
                "unless this policy is formally amended.",
            ]),
            ("Leave year and other types of leave", [
                "The leave year runs from 1 January to 31 December. Balances are calculated per leave year.",
                "Other types of leave, including parental leave, bereavement leave and statutory leave, are not covered "
                "by this policy. Employees who need one of these should contact People Operations, who will explain the "
                "applicable arrangements.",
            ]),
            ("Records and responsibilities", [
                "Employees are responsible for requesting leave in good time and for checking their balance. Managers are "
                "responsible for approving requests fairly and for planning team cover. People Operations maintains the "
                "leave records and answers questions about balances and eligibility.",
                "If an employee believes their balance is wrong, they should raise it with People Operations as soon as "
                "they notice the difference.",
            ]),
        ],
        "qa": [
            ("How many annual leave days do I get?", "18 days per leave year, credited at 1.5 days per month."),
            ("How much notice do I need for annual leave?", "At least 5 working days ahead."),
            ("How many sick days do I get?", "10 sick days per leave year. They do not carry forward and are not paid out."),
            ("When might I need a medical note?", "Documentation may be requested after more than 2 consecutive working days of sick leave."),
            ("How many annual days can I carry forward?", "Up to 5 days. They must be used by 31 March or they expire."),
            ("When does the leave year run?", "1 January to 31 December."),
            ("Where do I ask about parental or bereavement leave?", "Contact People Operations."),
        ],
    },
    {
        "file": "02_HR_Attendance_and_Working_Hours_Policy.pdf",
        "id": "HR-POL-002",
        "title": "Attendance and Working Hours Policy",
        "owner": "People Operations",
        "sections": [
            ("Scope", [
                "This policy sets out standard working hours and how attendance is recorded and corrected at Northstar "
                "Technologies. It applies to all employees unless a written arrangement says otherwise.",
                "Its purpose is to give teams a predictable rhythm of work and to make sure attendance records are accurate "
                "and fair to everyone.",
            ]),
            ("Standard working hours", [
                "Standard working hours are 9:30 a.m. to 6:00 p.m., Monday to Friday. This includes a 30-minute meal break, "
                "which leaves 8 working hours each day.",
                "Teams that need coverage at other times agree their schedules with their manager. Any agreed schedule "
                "should still total 8 working hours per day.",
            ]),
            ("Lateness and absence", [
                "An employee who will be late should tell their manager early and give an expected time of arrival (ETA). "
                "A short message in the team channel or a call is sufficient.",
                "An employee who cannot attend at all must report the absence before their start time, so that the manager "
                "can arrange cover. Absence is then recorded as leave of the appropriate type under the Leave Policy.",
                "Repeated unreported lateness or absence is discussed between the employee and their manager first and "
                "may be escalated to People Operations.",
            ]),
            ("Attendance records and corrections", [
                "Attendance is recorded automatically when employees check in and check out. Employees should review their "
                "own entries regularly.",
                "If an attendance entry is wrong, the employee must report it within 2 working days. Corrections are "
                "approved by the employee's manager or by People Operations.",
                "Entries reported after the 2 working day window can still be reviewed, but approval is not guaranteed "
                "and the manager or People Operations will want an explanation for the delay.",
            ]),
            ("Responsibilities", [
                "Employees are responsible for checking in and out accurately and reporting problems promptly. Managers "
                "are responsible for approving corrections and for dealing with attendance concerns fairly and "
                "consistently. People Operations keeps the records and supports managers.",
            ]),
        ],
        "qa": [
            ("What are the standard working hours?", "9:30 a.m. to 6:00 p.m., Monday to Friday, with a 30-minute meal break, giving 8 working hours."),
            ("What should I do if I am running late?", "Tell your manager early and give an expected time of arrival."),
            ("When do I report an absence?", "Before your start time."),
            ("How long do I have to report a wrong attendance entry?", "Within 2 working days."),
            ("Who approves attendance corrections?", "Your manager or People Operations."),
        ],
    },
    {
        "file": "03_HR_Work_From_Home_and_Hybrid_Work_Policy.pdf",
        "id": "HR-POL-003",
        "title": "Work From Home and Hybrid Work Policy",
        "owner": "People Operations",
        "sections": [
            ("Scope", [
                "This policy describes how employees may work from home or follow a hybrid pattern at Northstar "
                "Technologies. It applies to all employees whose role can reasonably be done remotely.",
            ]),
            ("Eligibility and approval", [
                "There is no automatic entitlement to work from home or to a hybrid arrangement. Each arrangement depends "
                "on the role, the team's needs and the employee's circumstances.",
                "The employee's manager approves remote or hybrid working, and People Operations is consulted. Approval "
                "must be given in writing before the arrangement starts. A verbal agreement is not sufficient.",
                "A manager may change or end an arrangement when business needs change. The manager should explain the "
                "reason and give the employee reasonable notice wherever possible.",
            ]),
            ("Security while working remotely", [
                "Employees working remotely must use the approved VPN to reach internal resources. Details are in the "
                "IT VPN and Remote Access Policy.",
                "Devices must be locked whenever they are left unattended, including at home. Work devices should be "
                "used in a way that keeps confidential information out of view of other people.",
            ]),
            ("Expenses and equipment", [
                "Expenses connected with working from home, such as equipment, furniture or connectivity costs, need prior "
                "written approval. Employees should not buy items first and expect reimbursement later.",
                "Company equipment issued for remote work remains Northstar property and is covered by the IT Hardware "
                "and Asset Management Policy.",
            ]),
            ("Attendance and availability", [
                "Employees working remotely follow the standard working hours in the Attendance and Working Hours "
                "Policy and remain reachable during those hours. Remote days are recorded in the attendance system.",
            ]),
        ],
        "qa": [
            ("Am I entitled to work from home?", "No. There is no automatic entitlement. Your manager approves it, with People Operations consulted."),
            ("When must approval be given?", "In writing, before the arrangement starts."),
            ("Can my manager change my arrangement?", "Yes, a manager may change the arrangement."),
            ("Do I need a VPN?", "Yes, the approved VPN is required for internal resources."),
            ("Are home-working expenses reimbursed automatically?", "No. Expenses need prior written approval."),
        ],
    },
    {
        "file": "04_IT_Password_and_Account_Security_Policy.pdf",
        "id": "IT-POL-001",
        "title": "Password and Account Security Policy",
        "owner": "IT Security Lead",
        "sections": [
            ("Scope", [
                "This policy applies to every Northstar Technologies employee and to every account used for company "
                "work, including email, collaboration tools, internal systems and approved cloud services.",
            ]),
            ("Password requirements", [
                "Passwords must be at least 14 characters long. A unique passphrase is recommended for each account, "
                "made of several unrelated words that are easy for you to remember and hard for others to guess.",
                "Passwords must never be reused across work accounts or shared with colleagues. Employees should store "
                "passwords in the approved password manager rather than on paper, in documents or in a browser that is "
                "not approved by IT.",
            ]),
            ("Multi-factor authentication", [
                "Multi-factor authentication (MFA) must be enabled wherever the system supports it.",
                "Never approve an MFA prompt that you did not initiate yourself. An unexpected prompt may mean that "
                "someone else is trying to use your password, and it should be reported to the IT Service Desk.",
            ]),
            ("Resetting a password", [
                "IT will never ask for your password, by email, chat, phone or in person. Treat any such request as a "
                "possible scam.",
                "To reset your password, use the self-service page at https://accounts.northstar-demo.example/reset. "
                "If that does not work, contact the IT Service Desk.",
            ]),
            ("Suspected compromise and exceptions", [
                "If you suspect that your account or password has been compromised, report it immediately to the IT "
                "Service Desk. Do not wait to be certain.",
                "Exceptions to this policy require approval from the IT Security Lead. Exceptions are recorded and "
                "reviewed regularly.",
            ]),
        ],
        "qa": [
            ("What is the minimum password length?", "14 characters."),
            ("Is MFA required?", "Yes, wherever the system supports it."),
            ("Should I approve an MFA prompt I did not start?", "Never approve it. Report it to the IT Service Desk."),
            ("Will IT ever ask for my password?", "No, IT never asks for your password."),
            ("How do I reset my password?", "Use https://accounts.northstar-demo.example/reset, otherwise contact the IT Service Desk."),
            ("Who approves exceptions?", "The IT Security Lead."),
        ],
    },
    {
        "file": "05_IT_VPN_and_Remote_Access_Policy.pdf",
        "id": "IT-POL-002",
        "title": "VPN and Remote Access Policy",
        "owner": "IT Infrastructure",
        "sections": [
            ("Scope", [
                "This policy covers how employees connect to internal Northstar Technologies resources from outside "
                "the office network.",
            ]),
            ("Approved remote access", [
                "Only the Northstar Secure Access VPN may be used to reach internal resources remotely. Other VPN "
                "products, personal tunnels and remote desktop tools are not approved.",
                "MFA codes are personal. Never share MFA codes with anyone, including colleagues and IT staff.",
            ]),
            ("Connecting to the VPN", [
                "To connect to the Northstar Secure Access VPN, follow these steps:",
                ("ol", [
                    "Open the Northstar Secure Access application on your work device.",
                    "Select your Northstar profile from the list of connections.",
                    "Sign in with your Northstar account credentials.",
                    "Approve the MFA prompt that you started yourself on your registered device.",
                    "Wait until the status shows that you are connected before opening internal resources.",
                ]),
            ]),
            ("Troubleshooting connection problems", [
                "If the VPN will not connect, work through these checks:",
                ("ul", [
                    "Check that your internet connection is working.",
                    "Set the date and time on your device to automatic.",
                    "Restart the VPN application.",
                    "Restart your device once.",
                ]),
                "If the problem continues, raise a ticket with the IT Service Desk.",
            ]),
            ("Raising a ticket and urgent outages", [
                "A VPN ticket must include the device name, the operating system, the error message, the approximate "
                "time of the problem, the network type (home, public or mobile) and the steps you have already tried.",
                "For urgent outages that affect many people, use the urgent incident channel rather than the normal "
                "ticket queue.",
            ]),
        ],
        "qa": [
            ("Which VPN may I use?", "Only the Northstar Secure Access VPN."),
            ("My VPN will not connect. What should I check?", "Check your internet, set date and time to automatic, restart the app, then restart your device once."),
            ("Can I share my MFA code?", "No, never share MFA codes."),
            ("What goes in a VPN ticket?", "Device name, OS, error message, approximate time, network type and steps tried."),
            ("Where do I report an urgent outage?", "Use the urgent incident channel."),
        ],
    },
    {
        "file": "06_IT_Hardware_and_Asset_Management_Policy.pdf",
        "id": "IT-POL-003",
        "title": "Hardware and Asset Management Policy",
        "owner": "IT Service Desk",
        "sections": [
            ("Scope", [
                "This policy applies to all laptops, phones, monitors, accessories and other equipment that Northstar "
                "Technologies issues to employees.",
            ]),
            ("Care, repairs and loan devices", [
                "Employees must not attempt to repair company devices themselves. All repairs go through the IT "
                "Service Desk.",
                "When inventory allows, IT may issue a loan device while a repair is in progress. Loan devices must be "
                "returned as soon as the original device is ready.",
                "Do not lend company devices to unauthorized people, including family and friends.",
            ]),
            ("Lost or stolen devices", [
                "A lost or stolen device must be reported immediately to the IT Service Desk. Include the asset tag or "
                "serial number so that the device can be identified and locked.",
                "If the device may have held confidential information, also follow the Information Security and "
                "Incident Reporting Policy.",
            ]),
            ("Replacement", [
                "Replacement is not automatic. IT decides using the age of the device, its warranty, the repair cost, "
                "the employee's need, security considerations and available inventory.",
            ]),
            ("Offboarding", [
                "All assets must be returned at offboarding. Do not wipe a device before returning it unless IT "
                "instructs you to do so.",
            ]),
        ],
        "qa": [
            ("Can I repair my laptop myself?", "No. Repairs go through the IT Service Desk."),
            ("My laptop was stolen. What do I do?", "Report it immediately to the IT Service Desk with the asset tag or serial number."),
            ("Will a broken device be replaced automatically?", "No. Replacement depends on age, warranty, repair cost, need, security and inventory."),
            ("Can I get a loan device?", "When inventory allows."),
            ("Should I wipe my device before returning it?", "Not unless IT instructs you to."),
        ],
    },
    {
        "file": "07_IT_Information_Security_and_Incident_Reporting_Policy.pdf",
        "id": "IT-POL-004",
        "title": "Information Security and Incident Reporting Policy",
        "owner": "IT Security Lead",
        "sections": [
            ("Scope", [
                "This policy applies to all employees and to all information held by or for Northstar Technologies. "
                "It explains how confidential information must be handled and how security incidents are reported.",
            ]),
            ("Handling confidential information", [
                "Do not put confidential data into public websites, personal cloud storage, unapproved AI services or "
                "personal messaging applications. Use only the tools that IT has approved for company information.",
                "When unsure whether a tool is approved, ask the IT Service Desk before using it.",
            ]),
            ("What to report", [
                "Report phishing emails, malware, data loss and unauthorized access immediately to the IT Service Desk. "
                "Early reports limit damage, and you will not be blamed for reporting in good faith.",
                "Do not investigate suspected malware yourself and do not delete it. Leave the device as it is so that "
                "IT can examine it.",
            ]),
            ("What to include in a report", [
                "A report should say what happened, when it happened, which systems were involved and what actions you "
                "have already taken.",
                "Never include passwords or one-time codes in a report.",
            ]),
            ("Follow-up", [
                "The IT Service Desk acknowledges each report and passes serious incidents to the IT Security Lead. "
                "Employees may be asked for further details and should cooperate promptly.",
            ]),
        ],
        "qa": [
            ("Can I paste confidential data into an AI chatbot?", "Not an unapproved AI service. Use only approved tools."),
            ("I got a phishing email. What do I do?", "Report it immediately to the IT Service Desk. Do not click links."),
            ("Should I delete suspected malware?", "No. Do not investigate or delete it. Report it."),
            ("What should an incident report include?", "What happened, when, which systems and what actions you took. Never passwords or one-time codes."),
        ],
    },
]


def _styles():
    ss = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("t", parent=ss["Title"], fontSize=20, leading=24, alignment=TA_LEFT, spaceAfter=8),
        "h": ParagraphStyle("h", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=13, leading=16,
                            spaceBefore=12, spaceAfter=5),
        "p": ParagraphStyle("p", parent=ss["BodyText"], fontName="Helvetica", fontSize=10.5, leading=14.5, spaceAfter=6),
        "li": ParagraphStyle("li", parent=ss["BodyText"], fontName="Helvetica", fontSize=10.5, leading=14.5),
        "item": ParagraphStyle("i", parent=ss["BodyText"], fontName="Helvetica", fontSize=10.5, leading=14.5,
                               leftIndent=16, spaceAfter=3),
        "q": ParagraphStyle("q", parent=ss["BodyText"], fontName="Helvetica-Bold", fontSize=10.5, leading=14, spaceAfter=1),
        "a": ParagraphStyle("a", parent=ss["BodyText"], fontName="Helvetica", fontSize=10.5, leading=14, spaceAfter=6),
        "n": ParagraphStyle("n", parent=ss["BodyText"], fontName="Helvetica-Oblique", fontSize=9, leading=12,
                            textColor=colors.HexColor("#444444"), spaceBefore=14),
        "cell": ParagraphStyle("c", parent=ss["BodyText"], fontName="Helvetica", fontSize=9.5, leading=12),
    }


def _page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#555555"))
    canvas.drawString(20 * mm, A4[1] - 12 * mm, HEADER)
    canvas.drawRightString(A4[0] - 20 * mm, 10 * mm, f"Page {doc.page}")
    canvas.restoreState()


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def build(policy: dict, out_dir: Path) -> Path:
    st = _styles()
    path = out_dir / policy["file"]
    doc = SimpleDocTemplate(
        str(path), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=20 * mm, bottomMargin=18 * mm,
        title=f"{policy['id']} {policy['title']}", author="Northstar Technologies (fictional)", invariant=1,
    )
    f = [Paragraph(_esc(policy["title"]), st["title"])]
    meta = [
        ["Policy ID", policy["id"]], ["Version", "1.0"], ["Owner", policy["owner"]],
        ["Effective", "1 January 2026"], ["Next review", "1 January 2027"],
        ["Status", "Synthetic demonstration document"],
    ]
    t = Table([[Paragraph(_esc(a), st["cell"]), Paragraph(_esc(b), st["cell"])] for a, b in meta],
              colWidths=[35 * mm, 100 * mm])
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                           ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EEF1F6"))]))
    f += [t, Spacer(1, 6)]
    for i, (title, blocks) in enumerate(policy["sections"], start=1):
        f.append(Paragraph(f"{i}. {_esc(title)}", st["h"]))
        for b in blocks:
            if isinstance(b, str):
                f.append(Paragraph(_esc(b), st["p"]))
            else:
                kind, items = b
                for n, x in enumerate(items, start=1):
                    mark = f"{n}." if kind == "ol" else "\u2022"
                    f.append(Paragraph(f"{mark} {_esc(x)}", st["item"]))
                f.append(Spacer(1, 6))
    f.append(Paragraph("Quick reference - common questions", st["h"]))
    for q, a in policy["qa"]:
        f += [Paragraph(f"Q: {_esc(q)}", st["q"]), Paragraph(f"A: {_esc(a)}", st["a"])]
    f.append(Paragraph(NOTICE, st["n"]))
    doc.build(f, onFirstPage=_page, onLaterPages=_page)
    return path


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for p in POLICIES:
        print("wrote", build(p, OUT_DIR).name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
