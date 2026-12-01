# Lab 5: Smart RFID System with Cloud & SD Logging

## Group Members

- Andy Eang

- Ngeabheng Chan

- Sereyvattanac Na
- 
## 1. Overview

In this lab, you will design and implement a smart RFID-based attendance system using an **ESP32** microcontroller and **MicroPython** (via Thonny IDE). The system integrates an **RFID-RC522** module, a **MicroSD Card** module, a **Buzzer**, and **Google Cloud Firestore**. When a user taps an RFID card or tag, the ESP32 reads its Unique Identifier (UID), verifies it against a student database, triggers real-time audio feedback via the buzzer, logs valid attendance records locally to an SD card in CSV format, and syncs the data remotely to Firestore.

---

## 2. Learning Outcomes (CLO Alignment)

- Integrate SPI-based RFID sensor (RC522) and MicroSD card module with ESP32
- Implement UID-based identification and student verification logic
- Design structured local data storage using CSV format
- Store attendance data locally (SD card) and remotely (Firebase Firestore)
- Implement real-time audio feedback using an active/passive buzzer
- Apply system integration across multiple SPI peripherals and cloud services

---

## 3. Connection & Hardware Setup

### Hardware Components

- ESP32 Dev Board (MicroPython firmware flashed)
- RFID-RC522 Reader Module & RFID Cards/Tags (SPI)
- MicroSD Card Module + FAT32-formatted MicroSD Card (SPI)
- Buzzer Module (Digital I/O)
- Breadboard and jumper wires
- USB cable + laptop with Thonny IDE
- 2.4 GHz Wi-Fi access (for NTP time sync and Firestore cloud logging)

> **Warning:** The RFID-RC522 module strictly operates at **3.3V**. Applying **5V** to the RFID-RC522 VCC pin will permanently burn the RFID module. Conversely, the MicroSD Card module requires **5V** on its VCC pin for its onboard 3.3V voltage regulator.

---

### Pin Connections

| Component | Component Pin | ESP32 Pin | Protocol | Description |
| :--- | :--- | :--- | :--- | :--- |
| **RFID-RC522** | 3.3V | 3.3V | — | Power supply (**3.3V ONLY**) |
| | RST | GPIO22 | Digital | Reset pin |
| | GND | GND | — | Ground |
| | IRQ | — | — | Unconnected |
| | MISO | GPIO19 | SPI (VSPI) | Master In Slave Out |
| | MOSI | GPIO23 | SPI (VSPI) | Master Out Slave In |
| | SCK | GPIO18 | SPI (VSPI) | Serial Clock |
| | SDA (CS) | GPIO16 | SPI (VSPI) | Chip Select / Slave Select |
| **MicroSD Module** | CS | GPIO13 | SPI (HSPI) | Chip Select |
| | SCK | GPIO14 | SPI (HSPI) | Serial Clock |
| | MOSI | GPIO15 | SPI (HSPI) | Master Out Slave In |
| | MISO | GPIO2 | SPI (HSPI) | Master In Slave Out |
| | VCC | 5V | — | Power supply (5V) |
| | GND | GND | — | Ground |
| **Buzzer** | VCC / I/O (+) | GPIO4 | Digital | Buzzer control signal |
| | GND (-) | GND | — | Ground |

---

## System Description & Architecture

### Attendance Verification Workflow

1. **Card Detection & UID Extraction**: The ESP32 continuously polls the RFID-RC522 reader. When a card enters the field, its hexadecimal UID is extracted.
2. **Database Lookup**: The extracted UID is compared against the predefined `STUDENT_DB` dictionary.
3. **Timestamp Generation**: Current date and time (synchronized via NTP or RTC) are formatted as `YYYY-MM-DD HH:MM:SS`.
4. **Valid Student Branch**:
   - Triggers a short confirmation beep on the buzzer (`0.3 seconds`).
   - Appends a new row (`UID, Name, StudentID, Major, DateTime`) to `/sd/attendance.csv`.
   - Sends an HTTP POST request with a structured JSON document to the Firebase Firestore REST API.
5. **Invalid / Unknown Card Branch**:
   - Triggers a long warning tone on the buzzer (`3.0 seconds`).
   - Prints `"Unknown Card"` to the serial monitor.
   - Skips both SD card logging and Firestore transmission.

---

## 4. Tasks & Implementation

### Task 1 - Read UID from RFID Card

**Objective:** Initialize the SPI bus and RFID-RC522 module, detect when an RFID card/tag is tapped, and retrieve its unique ID (UID).

![Task 1 Evidence](./screenshots/task1.jpg)

---

### Task 2 - Match UID with Student Database

**Objective:** Compare the scanned UID against a predefined student database dictionary to classify the tag as either a valid student or an unknown card.

![Task 2 Evidence](./screenshots/task2.jpg)

---

### Task 3 - Generate Current DateTime

**Objective:** Synchronize system time via NTP (with local timezone offset) and format the current timestamp strictly as `YYYY-MM-DD HH:MM:SS`.

---

### Task 4 - Valid UID Handling (Buzzer, SD Card CSV & Firestore)

**Objective:** When a valid student UID is detected, activate the buzzer for **0.3 seconds**, append the record to the SD card in CSV format (`UID, Name, StudentID, Major, DateTime`), and upload the attendance entry to Firebase Firestore.

**CSV Format (`attendance.csv`):**

```csv
UID,Name,StudentID,Major,DateTime
A1B2C3D4,Alice Smith,2023001,Robotics Engineering,2026-12-01 09:15:22
```

![SD Card CSV Output](./screenshots/sd_csv.png)
![Firestore Database Screenshot](./screenshots/firestore.png)

---

### Task 5 - Invalid UID Handling

**Objective:** When an unrecognized UID is scanned, activate the buzzer for **3 seconds**, display `"Unknown Card"` on the serial monitor, and prevent any data from being saved to the SD card or sent to Firestore.

![Unknown Card Evidence](./screenshots/unknown_card.jpg)

---
