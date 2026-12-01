# Lab 5: Smart RFID System with Cloud & SD Logging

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

### Configuration (`main.py`)

```python
# Wi-Fi Configuration
WIFI_SSID = "Robotic WIFI"
WIFI_PASS = "rbtWIFI@2025"

# Firebase Firestore Configuration
FIREBASE_PROJECT_ID = "your-firebase-project-id"
FIRESTORE_COLLECTION = "attendance"
FIRESTORE_URL = f"https://firestore.googleapis.com/v1/projects/{FIREBASE_PROJECT_ID}/databases/(default)/documents/{FIRESTORE_COLLECTION}"

# RFID-RC522 Pins (VSPI)
RFID_SCK  = 18
RFID_MOSI = 23
RFID_MISO = 19
RFID_RST  = 22
RFID_CS   = 16

# MicroSD Card Pins (HSPI)
SD_SCK  = 14
SD_MOSI = 15
SD_MISO = 2
SD_CS   = 13

# Buzzer Pin
BUZZER_PIN = 4

# Predefined Student Database (UID -> Student Info)
STUDENT_DB = {
    "A1B2C3D4": {"name": "Alice Smith", "student_id": "2023001", "major": "Robotics Engineering"},
    "12345678": {"name": "Bob Johnson", "student_id": "2023002", "major": "Computer Science"},
}
```

---

### Setup Instructions

#### 1. ESP32 & MicroPython Setup
1. Flash MicroPython firmware to the ESP32 if not already installed.
2. Wire the RFID-RC522, MicroSD Card module, and Buzzer according to the pin table above. Double-check that RFID-RC522 is connected to **3.3V** and MicroSD is connected to **5V**.
3. Upload the required MicroPython peripheral libraries to the ESP32 root directory via Thonny:
   - `mfrc522.py` — Driver for the RFID-RC522 reader
   - `sdcard.py` — Driver for the SPI MicroSD card module
4. Insert a FAT32-formatted MicroSD card into the SD module.
5. Update `WIFI_SSID`, `WIFI_PASS`, `FIREBASE_PROJECT_ID`, and `STUDENT_DB` in `main.py`.
6. Upload `main.py` to the ESP32 and run it in Thonny.

#### 2. Firebase Firestore Setup
1. Open the [Firebase Console](https://console.firebase.google.com/) and create a new project (or select an existing one).
2. Navigate to **Build → Firestore Database** and click **Create database**.
3. Start in **Test Mode** (or configure security rules to allow REST API writes) and select your preferred region.
4. Copy your **Project ID** from **Project Settings** and paste it into `FIREBASE_PROJECT_ID` in `main.py`.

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

### System Architecture

```
┌────────────────────────────────────────────────────────────────┐
│                             ESP32                              │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                   MicroPython Runtime                    │  │
│  │                                                          │  │
│  │  ┌──────────────┐  ┌──────────────┐  ┌────────────────┐  │  │
│  │  │  RFID-RC522  │  │ MicroSD Card │  │     Buzzer     │  │  │
│  │  │  (VSPI Bus)  │  │  (HSPI Bus)  │  │    (GPIO4)     │  │  │
│  │  └──────┬───────┘  └──────▲───────┘  └───────▲────────┘  │  │
│  │         │                 │                  │           │  │
│  │  ┌──────▼─────────────────┴──────────────────┴────────┐  │  │
│  │  │               Edge Attendance Logic                │  │  │
│  │  │  1. Extract Card UID                               │  │  │
│  │  │  2. Match UID against STUDENT_DB                   │  │  │
│  │  │  3. Generate Timestamp (YYYY-MM-DD HH:MM:SS)       │  │  │
│  │  │  4. Valid: Beep 0.3s -> Write CSV -> POST Cloud    │  │  │
│  │  │  5. Invalid: Beep 3.0s -> Print "Unknown Card"     │  │  │
│  │  └────────────────────────┬───────────────────────────┘  │  │
│  │                           │ HTTPS POST (JSON)            │  │
│  └───────────────────────────┼──────────────────────────────┘  │
└──────────────────────────────┼─────────────────────────────────┘
                               ▼
             ┌───────────────────────────────────┐
             │     Google Firebase Firestore     │
             │   Cloud Attendance Collection     │
             └───────────────────────────────────┘
```

---

## 4. Tasks & Implementation

### Task 1 - Read UID from RFID Card

**Objective:** Initialize the SPI bus and RFID-RC522 module, detect when an RFID card/tag is tapped, and retrieve its unique ID (UID).

**Implementation:**

```python
from machine import Pin, SPI
from mfrc522 import MFRC522

spi_rfid = SPI(2, baudrate=1000000, polarity=0, phase=0,
               sck=Pin(18), mosi=Pin(23), miso=Pin(19))
rdr = MFRC522(spi=spi_rfid, gpioRst=22, gpioCs=16)

def read_rfid_uid():
    (stat, tag_type) = rdr.request(rdr.REQIDL)
    if stat == rdr.OK:
        (stat, raw_uid) = rdr.anticoll()
        if stat == rdr.OK:
            uid = "".join(["{:02X}".format(x) for x in raw_uid])
            return uid
    return None
```

![Task 1 Evidence](./screenshots/task1.jpg)

---

### Task 2 - Match UID with Student Database

**Objective:** Compare the scanned UID against a predefined student database dictionary to classify the tag as either a valid student or an unknown card.

**Implementation:**

```python
STUDENT_DB = {
    "A1B2C3D4": {"name": "Alice Smith", "student_id": "2023001", "major": "Robotics Engineering"},
    "12345678": {"name": "Bob Johnson", "student_id": "2023002", "major": "Computer Science"},
}

def verify_student(uid):
    if uid in STUDENT_DB:
        return True, STUDENT_DB[uid]
    return False, None
```

![Task 2 Evidence](./screenshots/task2.jpg)

---

### Task 3 - Generate Current DateTime

**Objective:** Synchronize system time via NTP (with local timezone offset) and format the current timestamp strictly as `YYYY-MM-DD HH:MM:SS`.

**Implementation:**

```python
import ntptime
import time

# Synchronize clock over Wi-Fi
ntptime.settime()

# Timezone offset in seconds (e.g., UTC+7 = 7 * 3600 = 25200)
TZ_OFFSET = 7 * 3600

def get_current_datetime():
    t = time.localtime(time.time() + TZ_OFFSET)
    return "{:04d}-{:02d}-{:02d} {:02d}:{:02d}:{:02d}".format(
        t[0], t[1], t[2], t[3], t[4], t[5]
    )
```

---

### Task 4 - Valid UID Handling (Buzzer, SD Card CSV & Firestore)

**Objective:** When a valid student UID is detected, activate the buzzer for **0.3 seconds**, append the record to the SD card in CSV format (`UID, Name, StudentID, Major, DateTime`), and upload the attendance entry to Firebase Firestore.

**CSV Format (`attendance.csv`):**

```csv
UID,Name,StudentID,Major,DateTime
A1B2C3D4,Alice Smith,2023001,Robotics Engineering,2026-12-01 09:15:22
```

**Implementation:**

```python
import os
import uos
import urequests
from machine import Pin, SPI
import sdcard

buzzer = Pin(4, Pin.OUT)

# Mount SD Card on HSPI (SPI 1)
spi_sd = SPI(1, baudrate=1000000, sck=Pin(14), mosi=Pin(15), miso=Pin(2))
sd = sdcard.SDCard(spi_sd, Pin(13))
uos.mount(sd, "/sd")

CSV_PATH = "/sd/attendance.csv"

# Create CSV header if file does not exist
if "attendance.csv" not in os.listdir("/sd"):
    with open(CSV_PATH, "w") as f:
        f.write("UID,Name,StudentID,Major,DateTime\n")

def beep(duration_sec):
    buzzer.value(1)
    time.sleep(duration_sec)
    buzzer.value(0)

def log_to_sd(uid, student, dt_str):
    line = f"{uid},{student['name']},{student['student_id']},{student['major']},{dt_str}\n"
    with open(CSV_PATH, "a") as f:
        f.write(line)
    print("Saved to SD:", line.strip())

def send_to_firestore(uid, student, dt_str):
    payload = {
        "fields": {
            "UID": {"stringValue": uid},
            "Name": {"stringValue": student["name"]},
            "StudentID": {"stringValue": student["student_id"]},
            "Major": {"stringValue": student["major"]},
            "DateTime": {"stringValue": dt_str}
        }
    }
    try:
        res = urequests.post(FIRESTORE_URL, json=payload)
        print("Firestore Status:", res.status_code)
        res.close()
    except Exception as e:
        print("Firestore Upload Failed:", e)
```

![SD Card CSV Output](./screenshots/sd_csv.png)
![Firestore Database Screenshot](./screenshots/firestore.png)

---

### Task 5 - Invalid UID Handling

**Objective:** When an unrecognized UID is scanned, activate the buzzer for **3 seconds**, display `"Unknown Card"` on the serial monitor, and prevent any data from being saved to the SD card or sent to Firestore.

**Implementation:**

```python
# Main Loop Decision Logic
uid = read_rfid_uid()
if uid:
    is_valid, student = verify_student(uid)
    if is_valid:
        dt_str = get_current_datetime()
        print(f"Valid Student: {student['name']} ({uid}) at {dt_str}")
        beep(0.3)
        log_to_sd(uid, student, dt_str)
        send_to_firestore(uid, student, dt_str)
    else:
        print("Unknown Card")
        beep(3.0)
        # Do not save to SD card or send to Firestore
    time.sleep(1.5)  # Debounce delay to prevent duplicate reads
```

![Unknown Card Evidence](./screenshots/unknown_card.jpg)

---

## Technical Features

### Key Implementation Highlights

1. **Dual Independent SPI Buses**
   - Separates the **RFID-RC522** (`VSPI`: SCK=18, MOSI=23, MISO=19, CS=16) and the **MicroSD Card** (`HSPI`: SCK=14, MOSI=15, MISO=2, CS=13) onto dedicated hardware SPI controllers to prevent bus contention.

2. **Hybrid Local & Cloud Persistence**
   - Logs structured CSV entries locally on the SD card for offline reliability while simultaneously pushing JSON documents to Firebase Firestore via REST API.

3. **Distinct Audio Feedback**
   - Uses duration-encoded buzzer alerts (`0.3s` short pulse vs. `3.0s` continuous alarm) so users receive immediate confirmation without needing to inspect a screen.

4. **Strict Data Validation Gate**
   - Unregistered RFID tags are rejected at the edge, preventing unauthorized entries from polluting local CSV logs or cloud collections.

---

## 5. Submission & Academic Integrity

### Required Deliverables Checklist

- [ ] `main.py` (Complete MicroPython source code)
- [ ] System Flowchart Diagram
- [ ] CSV File (`attendance.csv` exported from the MicroSD card)
- [ ] Firestore Screenshot (Showing logged attendance documents)
- [ ] Demo Video (60–90 seconds demonstrating valid card scan, unknown card rejection, buzzer behavior, SD logging, and Firestore update)
- [ ] `README.md` (Project documentation)

### Academic Integrity Notice

> All submitted work—including code, flowcharts, logs, and demonstration videos—must be original. Code sharing or copying from other students is strictly prohibited.