USE SimpleClinicDB;
ALTER TABLE Appointments ADD COLUMN TimeSlot VARCHAR(20) NOT NULL;
ALTER TABLE Appointments ADD CONSTRAINT unique_appointment 
UNIQUE (DoctorID, AppointmentDate, TimeSlot);