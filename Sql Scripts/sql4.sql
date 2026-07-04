USE SimpleClinicDB;

CREATE TABLE Prescriptions (
    PrescriptionID INT AUTO_INCREMENT PRIMARY KEY,
    AppointmentID INT NOT NULL,
    Diagnosis VARCHAR(255),
    Medications VARCHAR(500), -- Changed from TEXT to VARCHAR
    Notes VARCHAR(500),       -- Changed from TEXT to VARCHAR
    FOREIGN KEY (AppointmentID) REFERENCES Appointments(AppointmentID) ON DELETE CASCADE
);