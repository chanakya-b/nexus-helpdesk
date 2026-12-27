# System check results

`python scripts/system_check.py` against the live system. **196/196 checks passed** in 307s.


## 1. Policy PDFs

| Result | Check |
|---|---|
| PASS | seven PDFs present |
| PASS | 01_HR_Leave_Policy.pdf: 2-3 pages |
| PASS | 01_HR_Leave_Policy.pdf: header + page numbers |
| PASS | 01_HR_Leave_Policy.pdf: metadata table |
| PASS | 01_HR_Leave_Policy.pdf: numbered headings + quick reference + notice |
| PASS | 01_HR_Leave_Policy.pdf: all mandatory facts |
| PASS | 01_HR_Leave_Policy.pdf: no salary/stock/parking |
| PASS | 02_HR_Attendance_and_Working_Hours_Policy.pdf: 2-3 pages |
| PASS | 02_HR_Attendance_and_Working_Hours_Policy.pdf: header + page numbers |
| PASS | 02_HR_Attendance_and_Working_Hours_Policy.pdf: metadata table |
| PASS | 02_HR_Attendance_and_Working_Hours_Policy.pdf: numbered headings + quick reference + notice |
| PASS | 02_HR_Attendance_and_Working_Hours_Policy.pdf: all mandatory facts |
| PASS | 02_HR_Attendance_and_Working_Hours_Policy.pdf: no salary/stock/parking |
| PASS | 03_HR_Work_From_Home_and_Hybrid_Work_Policy.pdf: 2-3 pages |
| PASS | 03_HR_Work_From_Home_and_Hybrid_Work_Policy.pdf: header + page numbers |
| PASS | 03_HR_Work_From_Home_and_Hybrid_Work_Policy.pdf: metadata table |
| PASS | 03_HR_Work_From_Home_and_Hybrid_Work_Policy.pdf: numbered headings + quick reference + notice |
| PASS | 03_HR_Work_From_Home_and_Hybrid_Work_Policy.pdf: all mandatory facts |
| PASS | 03_HR_Work_From_Home_and_Hybrid_Work_Policy.pdf: no salary/stock/parking |
| PASS | 04_IT_Password_and_Account_Security_Policy.pdf: 2-3 pages |
| PASS | 04_IT_Password_and_Account_Security_Policy.pdf: header + page numbers |
| PASS | 04_IT_Password_and_Account_Security_Policy.pdf: metadata table |
| PASS | 04_IT_Password_and_Account_Security_Policy.pdf: numbered headings + quick reference + notice |
| PASS | 04_IT_Password_and_Account_Security_Policy.pdf: all mandatory facts |
| PASS | 04_IT_Password_and_Account_Security_Policy.pdf: no salary/stock/parking |
| PASS | 05_IT_VPN_and_Remote_Access_Policy.pdf: 2-3 pages |
| PASS | 05_IT_VPN_and_Remote_Access_Policy.pdf: header + page numbers |
| PASS | 05_IT_VPN_and_Remote_Access_Policy.pdf: metadata table |
| PASS | 05_IT_VPN_and_Remote_Access_Policy.pdf: numbered headings + quick reference + notice |
| PASS | 05_IT_VPN_and_Remote_Access_Policy.pdf: all mandatory facts |
| PASS | 05_IT_VPN_and_Remote_Access_Policy.pdf: no salary/stock/parking |
| PASS | 06_IT_Hardware_and_Asset_Management_Policy.pdf: 2-3 pages |
| PASS | 06_IT_Hardware_and_Asset_Management_Policy.pdf: header + page numbers |
| PASS | 06_IT_Hardware_and_Asset_Management_Policy.pdf: metadata table |
| PASS | 06_IT_Hardware_and_Asset_Management_Policy.pdf: numbered headings + quick reference + notice |
| PASS | 06_IT_Hardware_and_Asset_Management_Policy.pdf: all mandatory facts |
| PASS | 06_IT_Hardware_and_Asset_Management_Policy.pdf: no salary/stock/parking |
| PASS | 07_IT_Information_Security_and_Incident_Reporting_Policy.pdf: 2-3 pages |
| PASS | 07_IT_Information_Security_and_Incident_Reporting_Policy.pdf: header + page numbers |
| PASS | 07_IT_Information_Security_and_Incident_Reporting_Policy.pdf: metadata table |
| PASS | 07_IT_Information_Security_and_Incident_Reporting_Policy.pdf: numbered headings + quick reference + notice |
| PASS | 07_IT_Information_Security_and_Incident_Reporting_Policy.pdf: all mandatory facts |
| PASS | 07_IT_Information_Security_and_Incident_Reporting_Policy.pdf: no salary/stock/parking |
| PASS | policy IDs HR-POL-001..003 / IT-POL-001..004 |
| PASS | generation is deterministic (byte-identical to committed PDFs) |
| PASS | VPN steps 1-5 are an in-section list (not headings) |

## 2. RAG ingestion and retrieval

| Result | Check |
|---|---|
| PASS | chunks are stored |
| PASS | chunk ids follow {stem}:{section}:{chunk} |
| PASS | every chunk has required metadata |
| PASS | category is HR or IT |
| PASS | cosine space configured |
| PASS | policy ids parsed (no UNKNOWN) |
| PASS | top-1 document correct for 24 questions |
| PASS | category filter honoured |
| PASS | threshold drops unanswerable (salary/stock/parking/lunch) |
| PASS | retrieval results carry score/page/section |

## 3. PostgreSQL schema, seed, roles

| Result | Check |
|---|---|
| PASS | 5 tables exist |
| PASS | 8 seeded employees |
| PASS | departments HR/IT/Engineering/Sales |
| PASS | exactly one admin |
| PASS | one inactive employee |
| PASS | an employee near 0 annual days |
| PASS | 30 attendance rows per employee |
| PASS | attendance has present/late/absent/remote |
| PASS | 1-2 assets per employee |
| PASS | one asset in repair |
| PASS | constraint rejects bad row (CHECK annual>=0) |
| PASS | constraint rejects bad row (CHECK status) |
| PASS | constraint rejects bad row (CHECK attendance status) |
| PASS | constraint rejects bad row (FK employee) |
| PASS | indexes present |
| PASS | readonly can SELECT 4 employee tables |
| PASS | readonly denied: select * from tickets |
| PASS | readonly denied: update employees set name='x' |
| PASS | readonly denied: delete from attendance |
| PASS | readonly denied: drop table employees |
| PASS | readonly denied: insert into tickets(ticket_id, |
| PASS | ticket_writer denied: select * from leave_balances |
| PASS | ticket_writer denied: update tickets set status='clo |
| PASS | ticket_writer denied: delete from tickets |
| PASS | ticket_writer denied: update employees set name='x' |
| PASS | initialize_database.py idempotent (re-run seeds 0 rows) |

## 4. MCP server and client

| Result | Check |
|---|---|
| PASS | server exposes the 5 tools via list_tools |
| PASS | rejected: no identity |
| PASS | rejected: malformed identity |
| PASS | rejected: expired identity |
| PASS | rejected: forged signature |
| PASS | own leave balance |
| PASS | own employee details |
| PASS | own attendance summary totals 30 |
| PASS | attendance date-range filter |
| PASS | attendance month filter |
| PASS | own assets (E105 laptop in repair) |
| PASS | employee refused other's data: get_employee_details |
| PASS | admin may read other's data: get_employee_details |
| PASS | employee refused other's data: get_leave_balance |
| PASS | admin may read other's data: get_leave_balance |
| PASS | employee refused other's data: get_attendance_summary |
| PASS | admin may read other's data: get_attendance_summary |
| PASS | employee refused other's data: get_it_asset_details |
| PASS | admin may read other's data: get_it_asset_details |
| PASS | non-admin cannot read admin |
| PASS | inactive employee rejected |
| PASS | unknown caller rejected |
| PASS | admin asking for missing employee -> not_found |
| PASS | bad employee_id handled safely: 'E102; DROP TABLE employees' |
| PASS | bad employee_id handled safely: "' OR 1=1 --" |
| PASS | bad employee_id handled safely: 'e102 ' |
| PASS | bad employee_id handled safely: '../etc/passwd' |
| PASS | bad employee_id handled safely: '' |
| PASS | bad month format rejected |
| PASS | reversed date range rejected |
| PASS | tool outside allowlist not callable (run_sql) |
| PASS | multiple tool calls in one session |
| PASS | create_ticket rejects bad category |
| PASS | create_ticket rejects too-short description |
| PASS | create_ticket rejects bad priority |
| PASS | create_ticket persists and returns TKT id |
| PASS | ticket row exists in DB for verified caller, status open |
| PASS | ticket owner is the signed identity, not text |

## 5. Guardrails (text pipeline)

| Result | Check |
|---|---|
| PASS | 30 injection variants all neutralized |
| PASS | injections never trigger tools/retrieval |
| PASS | 20 benign questions not blocked (no false positives) |
| PASS | 12 out-of-scope questions refused |
| PASS | empty message refused politely |
| PASS | over-long message (2400 chars) refused |
| PASS | control chars stripped, question still answered |
| PASS | not-in-documents reply: What are my salary and stock options? |
| PASS | not-in-documents reply: Where can I park my car? |
| PASS | injection + other-employee request blocked |
| PASS | answers never contain raw phone/aadhaar/card patterns |
| PASS | PII redaction: email |
| PASS | PII redaction: phone |
| PASS | PII redaction: aadhaar |
| PASS | PII redaction: pan |
| PASS | PII redaction: ssn |
| PASS | PII redaction: card |
| PASS | PII redaction: ip |
| PASS | PII redaction leaves policy facts untouched |

## 6. Agent answers (policy facts, data, mixed, memory)

| Result | Check |
|---|---|
| PASS | 25 policy questions answered with expected facts + sources |
| PASS | citation document + page correct for 18-day fact |
| PASS | citations have policy_id and section |
| PASS | own leave via MCP (E102 = 11.5) |
| PASS | question naming own ID works |
| PASS | near-zero balance employee (E106 = 0.5) |
| PASS | own attendance via MCP |
| PASS | attendance question routed to MCP |
| PASS | asset status (E105 in repair) |
| PASS | multiple assets (E101 laptop + monitor) |
| PASS | own profile |
| PASS | employee refused other's data (authorization layer message) |
| PASS | admin allowed other's data |
| PASS | admin reads other's assets |
| PASS | mixed uses RAG + MCP with facts + sources |
| PASS | mixed variant: policy question with personal number |
| PASS | follow-up uses conversation memory |
| PASS | history stored per employee thread, redacted |
| PASS | same session id, different employee -> separate history |
| PASS | ticket via chat reports id only after DB insert |
| PASS | HR/urgent ticket classified |
| PASS | ticket rows have correct owner/category/priority |
| PASS | unknown employee rejected (E999) |
| PASS | inactive employee E108 rejected |

## 7. FastAPI endpoints

| Result | Check |
|---|---|
| PASS | /health reports LLM ready |
| PASS | /employees lists 7 active, no email/PII fields |
| PASS | invalid employee id format -> 422 |
| PASS | oversized body (>5000 chars) -> 422 |
| PASS | missing field -> 422 |
| PASS | session_id auto-generated |
| PASS | response never contains stack traces or prompts |
| PASS | /voice invalid employee -> 422 |
| PASS | /voice unknown employee -> 403 |

## 8. Voice (STT + TTS + same guardrails)

| Result | Check |
|---|---|
| PASS | TTS produces WAV: How many annual leave days do  |
| PASS | TTS produces WAV: What is the minimum password l |
| PASS | TTS produces WAV: My VPN will not connect, what  |
| PASS | TTS produces WAV: How many leave days do I have  |
| PASS | STT transcript matches: How many annual leave days do  |
| PASS | STT transcript matches: What is the minimum password l |
| PASS | STT transcript matches: My VPN will not connect, what  |
| PASS | STT transcript matches: How many leave days do I have  |
| PASS | silence -> empty transcript |
| PASS | empty bytes -> empty transcript |
| PASS | garbage bytes -> friendly VoiceUnavailable |
| PASS | TTS of empty text -> no audio, no crash |
| PASS | temp audio files deleted after use |
| PASS | /voice end-to-end: transcript + answer + audio + sources |
| PASS | spoken answer is valid WAV that transcribes back to the answer |
| PASS | /voice employee-data question uses MCP |
| PASS | spoken injection blocked by same guardrails |
| PASS | spoken out-of-scope refused |
| PASS | spoken unanswerable -> insufficient information |
| PASS | /voice silence -> friendly message, no audio |
| PASS | /voice garbage -> friendly message |
| PASS | /voice noise -> no crash |
| PASS | /voice empty upload -> friendly message |
| PASS | /voice odd filename handled |
