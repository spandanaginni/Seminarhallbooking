"""
Student ID Record Manager  |  DataSpark Challenge Project #24
Run:  pip install streamlit pandas
      streamlit run app.py
"""
import json
import random
import re
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st
# ----------------------------------------------------------------------------
# 1. CONFIG & CONSTANTS
# ----------------------------------------------------------------------------
DATA_FILE = Path("students.json")
DEPARTMENTS = ["CSE", "ECE", "EEE", "MECH", "CIVIL", "IT", "AI&DS"]
FIELDS = ["roll_no", "name", "department", "year", "marks", "attendance", "email"]
PASS_MARK = 40          # below this -> Fail
MIN_ATTENDANCE = 75     # below this -> warning
ROLL_PATTERN = re.compile(r"^[A-Za-z0-9]{4,12}$")
EMAIL_PATTERN = re.compile(r"^[\w.+-]+@[\w-]+\.[\w.-]+$")
NAME_PATTERN = re.compile(r"^[A-Za-z][A-Za-z .'-]{1,49}$")

st.set_page_config(page_title="Student ID Record Manager", page_icon="🎓", layout="wide")

# ----------------------------------------------------------------------------
# 2. COLOURFUL BACKGROUND (CSS)
# ----------------------------------------------------------------------------
st.markdown(
    """
    <style>
    .stApp {
        background: linear-gradient(135deg, #ff9a9e 0%, #fad0c4 20%, #a18cd1 45%,
        
                                     #fbc2eb 65%, #84fab0 85%, #8fd3f4 100%);
        background-attachment: fixed;
    }
    .block-container {
        background: rgba(255, 255, 255, 0.82);
        border-radius: 20px;
        padding: 2rem 2.5rem !important;
        margin-top: 1rem;
        box-shadow: 0 8px 32px rgba(80, 40, 120, 0.25);
    }
    h1, h2, h3 { color: #4a1d96 !important; }
    [data-testid="stSidebar"] { background: rgba(255, 255, 255, 0.7); }
    [data-testid="stMetric"] {
        background: linear-gradient(135deg, #e0c3fc, #8ec5fc);
        padding: 14px; border-radius: 14px;
        box-shadow: 0 3px 10px rgba(0,0,0,0.12);
    }
    .banner {
        background: linear-gradient(90deg, #7f00ff, #e100ff);
        color: white; padding: 18px 24px; border-radius: 16px;
        font-size: 1.1rem; margin-bottom: 1rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ----------------------------------------------------------------------------
# 3. SAMPLE DATA (40 rows incl. boundary values and edge cases)
# ----------------------------------------------------------------------------
def make_sample_data():
    random.seed(24)
    first = ["Aarav", "Vivaan", "Ananya", "Diya", "Rohan", "Sneha", "Karthik", "Priya",
             "Arjun", "Meera", "Rahul", "Divya", "Siddharth", "Lakshmi", "Varun", "Pooja"]
    last = ["Reddy", "Sharma", "Rao", "Patel", "Kumar", "Naidu", "Verma", "Gupta"]
    rows = []
    for i in range(1, 37):
        name = f"{random.choice(first)} {random.choice(last)}"
        rows.append({
            "roll_no": f"24A{i:03d}",
            "name": name,
            "department": random.choice(DEPARTMENTS),
            "year": random.randint(1, 4),
            "marks": round(random.uniform(30, 98), 1),
            "attendance": round(random.uniform(60, 100), 1),
            "email": f"{name.split()[0].lower()}{i}@college.edu",
        })
    # boundary / edge cases
    rows += [
        {"roll_no": "24B001", "name": "Edge Zero", "department": "CSE", "year": 1,
         "marks": 0, "attendance": 0, "email": "edge.zero@college.edu"},
        {"roll_no": "24B002", "name": "Edge Perfect", "department": "ECE", "year": 4,
         "marks": 100, "attendance": 100, "email": "edge.perfect@college.edu"},
        {"roll_no": "24B003", "name": "Pass Boundary", "department": "IT", "year": 2,
         "marks": 40, "attendance": 75, "email": "pass.boundary@college.edu"},
        {"roll_no": "24B004", "name": "Just Failing", "department": "MECH", "year": 3,
         "marks": 39.9, "attendance": 74.9, "email": "just.failing@college.edu"},
    ]
    return rows


# ----------------------------------------------------------------------------
# 4. PERSISTENCE (JSON) with corrupted / missing file handling
# ----------------------------------------------------------------------------
def save_records(records):
    DATA_FILE.write_text(json.dumps(records, indent=2), encoding="utf-8")


def load_records():
    """Load records; create a clean seeded file if missing or corrupted."""
    try:
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            raise ValueError("Top-level JSON must be a list")
        # schema check: keep only dicts that contain all fields
        return [r for r in data if isinstance(r, dict) and all(f in r for f in FIELDS)]
    except FileNotFoundError:
        pass
    except (json.JSONDecodeError, ValueError):
        # keep a backup of the bad file, then start clean
        backup = DATA_FILE.with_suffix(f".corrupt-{datetime.now():%Y%m%d%H%M%S}.json")
        DATA_FILE.rename(backup)
        st.warning(f"Data file was corrupted. Backed up as {backup.name} and reset.")
    records = make_sample_data()
    save_records(records)
    return records


# ----------------------------------------------------------------------------
# 5. VALIDATION (defensive, centralised)
# ----------------------------------------------------------------------------
def validate_record(rec, existing, ignore_roll=None):
    """Return (clean_record, errors). Works for form input and CSV rows."""
    errors, clean = [], {}

    roll = str(rec.get("roll_no", "")).strip().upper()
    if not ROLL_PATTERN.match(roll):
        errors.append("Roll number must be 4-12 letters/digits (no spaces/symbols).")
    elif roll != ignore_roll and any(r["roll_no"] == roll for r in existing):
        errors.append(f"Roll number {roll} already exists.")
    clean["roll_no"] = roll

    name = " ".join(str(rec.get("name", "")).split())
    if not NAME_PATTERN.match(name):
        errors.append("Name must be 2-50 characters, letters only (. ' - allowed).")
    clean["name"] = name.title()

    dept = str(rec.get("department", "")).strip().upper()
    if dept not in DEPARTMENTS:
        errors.append(f"Department must be one of: {', '.join(DEPARTMENTS)}.")
    clean["department"] = dept

    for field, lo, hi, cast in [("year", 1, 4, int), ("marks", 0, 100, float),
                                ("attendance", 0, 100, float)]:
        try:
            value = cast(float(rec.get(field)))
            if not lo <= value <= hi:
                raise ValueError
            clean[field] = round(value, 1) if cast is float else value
        except (TypeError, ValueError):
            errors.append(f"{field.title()} must be a number between {lo} and {hi}.")
            clean[field] = None

    email = str(rec.get("email", "")).strip().lower()
    if not EMAIL_PATTERN.match(email):
        errors.append("Email format is invalid (example: name@college.edu).")
    clean["email"] = email

    return clean, errors


# ----------------------------------------------------------------------------
# 6. BUSINESS LOGIC: status, warnings, summary
# ----------------------------------------------------------------------------
def to_df(records):
    df = pd.DataFrame(records, columns=FIELDS)
    if df.empty:
        df["status"] = []
        return df
    df["status"] = df["marks"].apply(lambda m: "Pass" if m >= PASS_MARK else "Fail")
    return df


def get_warnings(df):
    """Threshold warning indicators."""
    warns = []
    for _, r in df.iterrows():
        if r["attendance"] < MIN_ATTENDANCE:
            warns.append((r["roll_no"], r["name"], f"Low attendance ({r['attendance']}% < {MIN_ATTENDANCE}%)"))
        if r["marks"] < PASS_MARK:
            warns.append((r["roll_no"], r["name"], f"Failing marks ({r['marks']} < {PASS_MARK})"))
        if r["marks"] == 0 or r["attendance"] == 0:
            warns.append((r["roll_no"], r["name"], "Anomalous entry (zero marks/attendance)"))
    return pd.DataFrame(warns, columns=["Roll No", "Name", "Warning"])


def build_summary(df):
    if df.empty:
        return {"total": 0}
    top = df.loc[df["marks"].idxmax()]
    return {
        "total": len(df),
        "avg_marks": round(df["marks"].mean(), 2),
        "avg_attendance": round(df["attendance"].mean(), 2),
        "pass_count": int((df["status"] == "Pass").sum()),
        "fail_count": int((df["status"] == "Fail").sum()),
        "pass_pct": round((df["status"] == "Pass").mean() * 100, 1),
        "topper": f"{top['name']} ({top['roll_no']}) - {top['marks']}",
        "by_dept": df.groupby("department")["marks"].mean().round(2).to_dict(),
    }


def markdown_report(df):
    s = build_summary(df)
    lines = [
        "# Student ID Record Manager - Summary Report",
        f"_Generated: {datetime.now():%Y-%m-%d %H:%M}_", "",
        f"- **Total students:** {s['total']}",
        f"- **Average marks:** {s.get('avg_marks')}",
        f"- **Average attendance:** {s.get('avg_attendance')}%",
        f"- **Pass / Fail:** {s.get('pass_count')} / {s.get('fail_count')} ({s.get('pass_pct')}% pass)",
        f"- **Topper:** {s.get('topper')}", "", "## Average marks by department",
        "| Department | Avg Marks |", "|---|---|",
    ]
    lines += [f"| {d} | {m} |" for d, m in s.get("by_dept", {}).items()]
    return "\n".join(lines)


def audit_log_text(df):
    s = build_summary(df)
    out = [f"AUDIT LOG - {datetime.now():%Y-%m-%d %H:%M:%S}", "=" * 50,
           f"Total records : {s['total']}",
           f"Avg marks     : {s.get('avg_marks')}",
           f"Avg attendance: {s.get('avg_attendance')}%", "", "WARNINGS:"]
    w = get_warnings(df)
    out += [f"  [{r['Roll No']}] {r['Name']}: {r['Warning']}" for _, r in w.iterrows()] or ["  None"]
    return "\n".join(out)


# ----------------------------------------------------------------------------
# 7. APP STATE
# ----------------------------------------------------------------------------
if "records" not in st.session_state:
    st.session_state.records = load_records()
records = st.session_state.records

st.title("🎓 Student ID Record Manager")
st.markdown(
    '<div class="banner">Store, search, validate and report on student records — '
    "data is saved automatically to <b>students.json</b> and survives restarts.</div>",
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("⚙️ Controls")
    st.caption(f"Records stored: **{len(records)}**")
    if st.button("🔄 Reset to sample data"):
        st.session_state.records = make_sample_data()
        save_records(st.session_state.records)
        st.rerun()

df = to_df(records)
tab_dash, tab_add, tab_search, tab_manage, tab_io = st.tabs(
    ["📊 Dashboard", "➕ Add Student", "🔍 Search", "✏️ Edit / Delete", "📥 Import / 📤 Export"]
)

# ----------------------------- DASHBOARD ------------------------------------
with tab_dash:
    s = build_summary(df)
    if s["total"] == 0:
        st.info("No records yet. Add a student to see the summary.")
    else:
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Total Students", s["total"])
        c2.metric("Avg Marks", s["avg_marks"])
        c3.metric("Avg Attendance", f"{s['avg_attendance']}%")
        c4.metric("Pass", s["pass_count"])
        c5.metric("Fail", s["fail_count"])
        st.success(f"🏆 Topper: {s['topper']}   |   Pass rate: {s['pass_pct']}%")

        left, right = st.columns(2)
        with left:
            st.subheader("Average marks by department")
            st.bar_chart(pd.Series(s["by_dept"]))
        with right:
            st.subheader("Marks distribution")
            bins = pd.cut(df["marks"], [-0.1, 39.99, 59.99, 79.99, 100],
                          labels=["<40", "40-59", "60-79", "80-100"])
            st.bar_chart(bins.value_counts().sort_index())

        st.subheader("⚠️ Threshold warnings")
        warn_df = get_warnings(df)
        if warn_df.empty:
            st.success("No warnings.")
        else:
            st.warning(f"{len(warn_df)} warning(s) found")
            st.dataframe(warn_df, use_container_width=True, hide_index=True)

# ----------------------------- ADD ------------------------------------------
with tab_add:
    st.subheader("Add a new student")
    with st.form("add_form", clear_on_submit=False):
        a, b = st.columns(2)
        roll = a.text_input("Roll number *", placeholder="e.g. 24A101")
        name = b.text_input("Full name *")
        dept = a.selectbox("Department *", DEPARTMENTS)
        year = b.selectbox("Year *", [1, 2, 3, 4])
        marks = a.number_input("Marks (0-100) *", value=0.0, step=0.5, format="%.1f")
        attendance = b.number_input("Attendance % (0-100) *", value=0.0, step=0.5, format="%.1f")
        email = st.text_input("Email *", placeholder="name@college.edu")
        submitted = st.form_submit_button("💾 Save record")
    if submitted:
        clean, errs = validate_record(
            {"roll_no": roll, "name": name, "department": dept, "year": year,
             "marks": marks, "attendance": attendance, "email": email}, records)
        if errs:
            for e in errs:
                st.error(e)
        else:
            records.append(clean)
            save_records(records)
            st.success(f"Saved {clean['name']} ({clean['roll_no']}) ✅")
            st.balloons()
            st.rerun()

# ----------------------------- SEARCH ---------------------------------------
with tab_search:
    st.subheader("Search records")
    roll_q = st.text_input("🔢 Search by Roll Number (exact)")
    if roll_q.strip():
        hit = df[df["roll_no"] == roll_q.strip().upper()]
        if hit.empty:
            st.error("No student found with that roll number.")
        else:
            st.success("Student found!")
            st.dataframe(hit, use_container_width=True, hide_index=True)

    st.markdown("---")
    st.markdown("**Keyword & category filters**")
    f1, f2, f3, f4 = st.columns(4)
    kw = f1.text_input("Keyword (name / email / roll)")
    f_dept = f2.multiselect("Department", DEPARTMENTS)
    f_year = f3.multiselect("Year", [1, 2, 3, 4])
    f_status = f4.multiselect("Status", ["Pass", "Fail"])
    res = df.copy()
    if kw.strip():
        k = kw.strip().lower()
        res = res[res.apply(lambda r: k in f"{r['name']} {r['email']} {r['roll_no']}".lower(), axis=1)]
    if f_dept:
        res = res[res["department"].isin(f_dept)]
    if f_year:
        res = res[res["year"].isin(f_year)]
    if f_status:
        res = res[res["status"].isin(f_status)]
    st.caption(f"{len(res)} result(s)")
    st.dataframe(res, use_container_width=True, hide_index=True)

# ----------------------------- EDIT / DELETE --------------------------------
with tab_manage:
    st.subheader("Edit or delete a record")
    if not records:
        st.info("Nothing to manage yet.")
    else:
        choice = st.selectbox("Select roll number", [r["roll_no"] for r in records])
        cur = next(r for r in records if r["roll_no"] == choice)
        with st.form("edit_form"):
            a, b = st.columns(2)
            e_name = a.text_input("Name", cur["name"])
            e_dept = b.selectbox("Department", DEPARTMENTS, index=DEPARTMENTS.index(cur["department"]))
            e_year = a.selectbox("Year", [1, 2, 3, 4], index=int(cur["year"]) - 1)
            e_marks = b.number_input("Marks", value=float(cur["marks"]), step=0.5, format="%.1f")
            e_att = a.number_input("Attendance %", value=float(cur["attendance"]), step=0.5, format="%.1f")
            e_mail = b.text_input("Email", cur["email"])
            update = st.form_submit_button("✅ Update")
        if update:
            clean, errs = validate_record(
                {"roll_no": choice, "name": e_name, "department": e_dept, "year": e_year,
                 "marks": e_marks, "attendance": e_att, "email": e_mail},
                records, ignore_roll=choice)
            if errs:
                for e in errs:
                    st.error(e)
            else:
                records[records.index(cur)] = clean
                save_records(records)
                st.success("Record updated.")
                st.rerun()
        if st.button("🗑️ Delete this record"):
            records.remove(cur)
            save_records(records)
            st.success(f"Deleted {choice}.")
            st.rerun()

# ----------------------------- IMPORT / EXPORT ------------------------------
with tab_io:
    st.subheader("📥 Bulk CSV import")
    st.caption("CSV must have columns: " + ", ".join(FIELDS))
    up = st.file_uploader("Upload legacy CSV", type="csv")
    if up is not None and st.button("Import now"):
        try:
            raw = pd.read_csv(up, dtype=str).fillna("")
            raw.columns = [c.strip().lower() for c in raw.columns]
            missing = [f for f in FIELDS if f not in raw.columns]
            if missing:
                st.error(f"Missing columns: {', '.join(missing)}")
            else:
                ok, log = 0, []
                for i, row in raw.iterrows():
                    clean, errs = validate_record(row.to_dict(), records)
                    if errs:
                        log.append({"row": i + 2, "roll_no": row["roll_no"], "errors": " | ".join(errs)})
                    else:
                        records.append(clean)
                        ok += 1
                save_records(records)
                st.success(f"Imported {ok} row(s); {len(log)} rejected.")
                if log:
                    log_df = pd.DataFrame(log)
                    st.dataframe(log_df, use_container_width=True, hide_index=True)
                    st.download_button("Download error log (CSV)",
                                       log_df.to_csv(index=False), "import_errors.csv")
        except Exception as exc:  # unreadable / empty file
            st.error(f"Could not read the file: {exc}")

    st.markdown("---")
    st.subheader("📤 Export reports")
    e1, e2, e3 = st.columns(3)
    e1.download_button("📄 Markdown summary", markdown_report(df), "summary_report.md")
    e2.download_button("📝 Text audit log", audit_log_text(df), "audit_log.txt")
    e3.download_button("📊 CSV report", df.to_csv(index=False), "student_report.csv")