# app.py
import streamlit as st
import sqlite3
from sqlite3 import Connection
from datetime import datetime, date
import pandas as pd

# ---------- DATABASE ----------
DB_PATH = "dental_app.db"

def get_db() -> Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS patients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        father_name TEXT,
        dob TEXT,
        address TEXT,
        created_at TEXT
    );
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS visits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_db_id INTEGER NOT NULL,
        visit_date TEXT NOT NULL,
        treatment TEXT,
        medications TEXT,
        next_appointment TEXT,
        notes TEXT,
        created_at TEXT,
        FOREIGN KEY(patient_db_id) REFERENCES patients(id)
    );
    """)
    conn.commit()
    conn.close()

# ---------- AUTH ----------
ADMIN_USERNAME = "kavi"
ADMIN_PASSWORD = "Kavi@123!"

def verify_admin(username, password):
    return username == ADMIN_USERNAME and password == ADMIN_PASSWORD

# ---------- PATIENTS ----------
def add_patient(pid, name, fname, dob_str, addr):
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("""
        INSERT INTO patients (patient_id, name, father_name, dob, address, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (pid, name, fname, dob_str, addr, datetime.utcnow().isoformat()))
        conn.commit()
        return True, "Patient added."
    except sqlite3.IntegrityError:
        return False, "Patient ID already exists."
    finally:
        conn.close()

def get_patient_by_id(pid):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM patients WHERE patient_id=?", (pid,))
    r = cur.fetchone()
    conn.close()
    return r

def get_patient_by_dbid(dbid):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM patients WHERE id=?", (dbid,))
    r = cur.fetchone()
    conn.close()
    return r

def list_patients(search=""):
    conn = get_db()
    cur = conn.cursor()
    if search:
        cur.execute("""
        SELECT p.id, p.patient_id, p.name, p.father_name, p.dob, p.address,
               MAX(v.visit_date) as last_visit
        FROM patients p
        LEFT JOIN visits v ON v.patient_db_id = p.id
        WHERE p.name LIKE ? OR p.patient_id LIKE ?
        GROUP BY p.id ORDER BY p.name
        """, (f"%{search}%", f"%{search}%"))
    else:
        cur.execute("""
        SELECT p.id, p.patient_id, p.name, p.father_name, p.dob, p.address,
               MAX(v.visit_date) as last_visit
        FROM patients p
        LEFT JOIN visits v ON v.patient_db_id = p.id
        GROUP BY p.id ORDER BY p.name
        """)
    rows = cur.fetchall()
    conn.close()
    return rows

def delete_patient(dbid):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM visits WHERE patient_db_id=?", (dbid,))
    cur.execute("DELETE FROM patients WHERE id=?", (dbid,))
    conn.commit()
    conn.close()

# ---------- VISITS ----------
def add_visit(pid, vdate_str, treat, meds, nexta_str, notes):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO visits (patient_db_id, visit_date, treatment, medications, next_appointment, notes, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (pid, vdate_str, treat, meds, nexta_str, notes, datetime.utcnow().isoformat()))
    conn.commit()
    conn.close()

def get_visits(pid):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM visits WHERE patient_db_id=? ORDER BY visit_date DESC", (pid,))
    rows = cur.fetchall()
    conn.close()
    return rows

def delete_visit(vid):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM visits WHERE id=?", (vid,))
    conn.commit()
    conn.close()

# ---------- INIT ----------
st.set_page_config("Dental Clinic", layout="wide")
init_db()

# ---------- SESSION ----------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = None

def logout():
    st.session_state.logged_in = False
    st.session_state.username = None
    st.rerun()

# ---------- LOGIN ----------
def login_ui():
    st.title("🦷 Dental Clinic Login")
    with st.form("login"):
        u = st.text_input("Username")
        p = st.text_input("Password", type="password")
        s = st.form_submit_button("Login")
        if s:
            if verify_admin(u, p):
                st.session_state.logged_in = True
                st.session_state.username = u
                st.success("Logged in successfully!")
                st.rerun()
            else:
                st.error("Invalid admin credentials.")

# ---------- MAIN ----------
def main_ui():
    st.sidebar.title("Dental Clinic")
    st.sidebar.write(f"👤 {st.session_state.username}")
    if st.sidebar.button("Logout"):
        logout()

    menu = st.sidebar.radio("Navigation", ["Home", "Log / Search Patients"])

    if menu == "Home":
        st.header("➕ Add Patient Details")
        with st.form("add_patient"):
            pid = st.text_input("Patient ID (unique)")
            name = st.text_input("Patient Name")
            fname = st.text_input("Father's / Guardian's Name")
            dob = st.date_input("Date of Birth", value=date.today())
            dob_str = dob.strftime("%d/%m/%Y")
            addr = st.text_area("Address")

            st.subheader("Visit Details")
            vdate = st.date_input("Visit Date", value=date.today())
            vdate_str = vdate.strftime("%d/%m/%Y")
            treat = st.text_area("Treatment undergone")
            meds = st.text_area("Medications prescribed")
            nexta = st.date_input("Next Appointment (optional)", value=None)
            nexta_str = nexta.strftime("%d/%m/%Y") if nexta else ""
            notes = st.text_area("Notes (optional)")

            sub = st.form_submit_button("Save")
            if sub:
                ok, msg = add_patient(pid.strip(), name.strip(), fname.strip(), dob_str, addr.strip())
                if ok:
                    pat = get_patient_by_id(pid.strip())
                    add_visit(pat["id"], vdate_str, treat, meds, nexta_str, notes)
                    st.success("Patient and visit saved.")
                else:
                    st.warning(msg)

    elif menu == "Log / Search Patients":
        st.header("🧾 Patient Log")
        q = st.text_input("Search by name or ID")
        patients = list_patients(q)
        if not patients:
            st.info("No patients found.")
        else:
            df = pd.DataFrame([{
                "Patient ID": r["patient_id"],
                "Name": r["name"],
                "Father's Name": r["father_name"],
                "DOB": r["dob"],  # Already stored as dd/mm/yyyy
                "Address": r["address"],
                "Last Visit": r["last_visit"]
            } for r in patients])
            st.dataframe(df, height=300)

            options = {f"{r['patient_id']} — {r['name']}": r["id"] for r in patients}
            sel = st.selectbox("Select patient to view details", [""] + list(options.keys()))
            if sel:
                pid = options[sel]
                p = get_patient_by_dbid(pid)
                st.subheader(f"🧍 {p['name']} (ID: {p['patient_id']})")
                st.markdown(f"**Father's Name:** {p['father_name']}  \n**DOB:** {p['dob']}  \n**Address:** {p['address']}")

                visits = get_visits(pid)
                if visits:
                    st.markdown("### Visit History")
                    for v in visits:
                        with st.expander(f"🗓️ {v['visit_date']} — Treatment Summary"):
                            st.write(f"**Treatment:** {v['treatment']}")
                            st.write(f"**Medications:** {v['medications']}")
                            st.write(f"**Next Appointment:** {v['next_appointment']}")
                            st.write(f"**Notes:** {v['notes']}")
                            if st.button(f"❌ Delete this visit (ID {v['id']})", key=f"delv_{v['id']}"):
                                delete_visit(v["id"])
                                st.success("Visit deleted.")
                                st.rerun()

                else:
                    st.info("No visits yet.")

                st.markdown("---")
                st.subheader("Add Follow-up Visit")
                with st.form("add_visit"):
                    vd = st.date_input("Visit date", value=date.today())
                    vd_str = vd.strftime("%d/%m/%Y")
                    tr = st.text_area("Treatment")
                    md = st.text_area("Medications")
                    nx = st.date_input("Next Appointment", value=None)
                    nx_str = nx.strftime("%d/%m/%Y") if nx else ""
                    nt = st.text_area("Notes")
                    sub = st.form_submit_button("Add Visit")
                    if sub:
                        add_visit(pid, vd_str, tr, md, nx_str, nt)
                        st.success("Visit added.")
                        st.rerun()

                if st.button(f"🗑️ Delete this patient and all visits", key=f"delp_{pid}"):
                    delete_patient(pid)
                    st.success("Patient deleted.")
                    st.rerun()

# ---------- RUN ----------
if not st.session_state.logged_in:
    login_ui()
else:
    main_ui()
