from flask import Flask, render_template, request, redirect, url_for
import mysql.connector

app = Flask(__name__)

def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="Pandu@2006", 
        database="SimpleClinicDB"
    )

@app.route('/')
def home():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT COUNT(*) AS total FROM Patients")
    p_count = cursor.fetchone()['total']

    cursor.execute("SELECT COUNT(*) AS total FROM Doctors")
    d_count = cursor.fetchone()['total']

    cursor.execute("SELECT COUNT(*) AS total FROM Appointments")
    a_count = cursor.fetchone()['total']

    query_best = """
        SELECT d.FullName, COUNT(a.AppointmentID) as ApptCount
        FROM Doctors d
        JOIN Appointments a ON d.DoctorID = a.DoctorID
        GROUP BY d.DoctorID
        ORDER BY ApptCount DESC
        LIMIT 1
    """
    cursor.execute(query_best)
    best_doctor_data = cursor.fetchone()

    if best_doctor_data:
        best_doc = best_doctor_data['FullName']
        best_doc_count = best_doctor_data['ApptCount']
    else:
        best_doc = "N/A"
        best_doc_count = 0

    cursor.close()
    conn.close()

    return render_template('index.html', 
                           p_count=p_count, 
                           d_count=d_count, 
                           a_count=a_count,
                           best_doc=best_doc,
                           best_count=best_doc_count)

@app.route('/appointments')
def view_appointments():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    query = """
    SELECT 
        a.AppointmentID, p.PatientID, p.FullName AS PatientName, 
        d.FullName AS DoctorName, a.AppointmentDate, a.TimeSlot, a.Status,
        pr.PrescriptionID
    FROM Appointments a
    JOIN Patients p ON a.PatientID = p.PatientID
    JOIN Doctors d ON a.DoctorID = d.DoctorID
    LEFT JOIN Prescriptions pr ON a.AppointmentID = pr.AppointmentID
    """
    cursor.execute(query)
    all_appointments = cursor.fetchall()
    
    cursor.close()
    conn.close()
    return render_template('appointments.html', appointments=all_appointments)

@app.route('/register', methods=['GET', 'POST'])
def register_patient():
    if request.method == 'POST':
        name = request.form['name']
        age = request.form['age']
        phone = request.form['phone']
        password = request.form['password'] 
        
        conn = get_db_connection()
        cursor = conn.cursor()
        query = "INSERT INTO Patients (FullName, Age, Phone, Password) VALUES (%s, %s, %s, %s)"
        cursor.execute(query, (name, age, phone, password))
        conn.commit()
        cursor.close()
        conn.close()
        return redirect(url_for('home'))
    return render_template('register.html')

@app.route('/book', methods=['GET', 'POST'])
def book_appointment():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    selected_specialty = request.args.get('specialty')

    if selected_specialty and selected_specialty != "All":
        cursor.execute("SELECT * FROM Doctors WHERE Specialization = %s", (selected_specialty,))
    else:
        cursor.execute("SELECT * FROM Doctors")
    
    doctors = cursor.fetchall()

    cursor.execute("SELECT DISTINCT Specialization FROM Doctors")
    specs = cursor.fetchall()

    cursor.execute("SELECT PatientID, FullName FROM Patients")
    patients = cursor.fetchall()

    if request.method == 'POST':
        pat_id = request.form['patient_id']
        doc_id = request.form['doctor_id']
        appt_date = request.form['date']
        timeslot = request.form['timeslot']
        input_password = request.form['password']

        cursor.execute("SELECT Password FROM Patients WHERE PatientID = %s", (pat_id,))
        result = cursor.fetchone()

        if result and result['Password'] == input_password:
            try:
                query = "INSERT INTO Appointments (DoctorID, PatientID, AppointmentDate, TimeSlot) VALUES (%s, %s, %s, %s)"
                cursor.execute(query, (doc_id, pat_id, appt_date, timeslot))
                conn.commit()
                
                cursor.close()
                conn.close()
                return redirect(url_for('view_appointments'))
            
            except mysql.connector.Error as err:
                if err.errno == 1062:
                    return "<h1>Error: This Doctor is already booked for that time!</h1><br><a href='/book'>Try a different slot</a>"
                return f"Database Error: {err}"
        else:
            return "<h1>Incorrect Password!</h1><br><a href='/book'>Try Again</a>"

    cursor.close()
    conn.close()
    return render_template('book.html', doctors=doctors, patients=patients, specs=specs, current_spec=selected_specialty)

@app.route('/confirm_cancel/<int:id>')
def confirm_cancel(id):
    return render_template('confirm_cancel.html', appt_id=id)

@app.route('/secure_delete', methods=['POST'])
def secure_delete():
    appt_id = request.form['appt_id']
    pat_id = request.form['patient_id']
    password = request.form['password']

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    query = """
    SELECT p.Password 
    FROM Appointments a 
    JOIN Patients p ON a.PatientID = p.PatientID 
    WHERE a.AppointmentID = %s AND a.PatientID = %s
    """
    cursor.execute(query, (appt_id, pat_id))
    result = cursor.fetchone()

    if result and result['Password'] == password:
        cursor.execute("DELETE FROM Appointments WHERE AppointmentID = %s", (appt_id,))
        conn.commit()
        cursor.close()
        conn.close()
        return redirect(url_for('view_appointments'))
    else:
        cursor.close()
        conn.close()
        return "<h1>Unauthorized! Incorrect ID or Password.</h1><a href='/appointments'>Back</a>"

@app.route('/add_doctor', methods=['GET', 'POST'])
def add_doctor():
    if request.method == 'POST':
        name = request.form['name']
        spec = request.form['specialization']
        phone = request.form['phone']
        password = request.form['password'] 

        conn = get_db_connection()
        cursor = conn.cursor()
       
        query = "INSERT INTO Doctors (FullName, Specialization, Phone, Password) VALUES (%s, %s, %s, %s)"
        cursor.execute(query, (name, spec, phone, password))
        conn.commit()
        cursor.close()
        conn.close()
        return redirect(url_for('home'))
    return render_template('add_doctor.html')

@app.route('/add_prescription/<int:appt_id>', methods=['GET', 'POST'])
def add_prescription(appt_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        diagnosis = request.form['diagnosis']
        meds = request.form['medications']
        notes = request.form['notes']
        input_password = request.form['doc_password']

        try:
            
            verify_query = """
                SELECT d.Password 
                FROM Appointments a 
                JOIN Doctors d ON a.DoctorID = d.DoctorID 
                WHERE a.AppointmentID = %s
            """
            cursor.execute(verify_query, (appt_id,))
            result = cursor.fetchone()

           
            if result and result['Password'] == input_password:
                
                insert_query = "INSERT INTO Prescriptions (AppointmentID, Diagnosis, Medications, Notes) VALUES (%s, %s, %s, %s)"
                cursor.execute(insert_query, (appt_id, diagnosis, meds, notes))
                conn.commit()
                
                cursor.close()
                conn.close()
                return redirect(url_for('view_appointments'))
            else:
                cursor.close()
                conn.close()
                return "<h1>Access Denied: Incorrect Doctor Password!</h1><a href='/appointments'>Back</a>"

        except mysql.connector.Error as err:
            cursor.close()
            conn.close()
            if err.errno == 1062: # Duplicate entry for AppointmentID
                return "<h1>Error: A prescription already exists for this appointment!</h1><a href='/appointments'>Back</a>"
            return f"Database Error: {err}"

    # GET request: just show the form
    cursor.close()
    conn.close()
    return render_template('add_prescription.html', appt_id=appt_id)

@app.route('/view_prescription/<int:appt_id>')
def view_prescription(appt_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    query = """
    SELECT p.FullName as PatientName, d.FullName as DoctorName, 
           pr.Diagnosis, pr.Medications, pr.Notes, a.AppointmentDate
    FROM Prescriptions pr
    JOIN Appointments a ON pr.AppointmentID = a.AppointmentID
    JOIN Patients p ON a.PatientID = p.PatientID
    JOIN Doctors d ON a.DoctorID = d.DoctorID
    WHERE pr.AppointmentID = %s
    """
    cursor.execute(query, (appt_id,))
    rx = cursor.fetchone()
    
    cursor.close()
    conn.close()
    return render_template('view_rx.html', rx=rx)

# ALWAYS KEEP THIS AT THE VERY BOTTOM
if __name__ == '__main__':
    app.run(debug=True)