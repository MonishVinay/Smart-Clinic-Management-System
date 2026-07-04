USE SimpleClinicDB;
ALTER TABLE Prescriptions ADD CONSTRAINT unique_prescription_per_appt 
UNIQUE (AppointmentID);