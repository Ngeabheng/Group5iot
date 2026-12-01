import network, ntptime, time, os, gc, urequests, sdcard
from machine import Pin, SPI
from mfrc522 import MFRC522

# ---------------- CONFIG ----------------
SSID = "Robotic WIFI"
PASSWORD = "rbtWIFI@2025"
PROJECT_ID = "rfid-d207d"
API_KEY = "AIzaSyDHPaSKnGdKIafneboQVJa2cmHzqkcSb1E"

FIRESTORE_URL = (
    "https://firestore.googleapis.com/v1/projects/{}/databases/(default)/documents/attendance?key={}"
).format(PROJECT_ID, API_KEY)

UTC_OFFSET = 7 * 3600  # Cambodia UTC+7
CSV_PATH = "/sd/attendance.csv"
CSV_HEADER = "UID,Name,StudentID,Major,DateTime\n"

# ---------------- STUDENT DATABASE ----------------
STUDENTS = {
    "19573168228198": {"name": "Chan Ngeabheng", "student_id": "2025416", "major": "Computer Science"},
}

# ---------------- HARDWARE INIT ----------------
buzzer = Pin(4, Pin.OUT, value=0)

# RC522: sck, mosi, miso, rst, cs  (wendlers mfrc522.py)
rc_spi = SPI(2, baudrate=1000000, polarity=0, phase=0,
             sck=Pin(18), mosi=Pin(23), miso=Pin(19))
reader = MFRC522(rc_spi, Pin(22), Pin(16))

# SD card on its own SPI bus
sd_spi = SPI(1, baudrate=1000000, polarity=0, phase=0,
             sck=Pin(14), mosi=Pin(15), miso=Pin(2))
sd = sdcard.SDCard(sd_spi, Pin(13))
os.mount(sd, "/sd")
print("SD mounted")

if "attendance.csv" not in os.listdir("/sd"):
    with open(CSV_PATH, "w") as f:
        f.write(CSV_HEADER)


def beep(seconds):
    buzzer.value(1)
    time.sleep(seconds)
    buzzer.value(0)


# ---------------- WIFI + TIME ----------------
def connect_wifi(timeout=20):
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        wlan.connect(SSID, PASSWORD)
        t = 0
        while not wlan.isconnected() and t < timeout:
            time.sleep(1)
            t += 1
    print("WiFi:", wlan.ifconfig() if wlan.isconnected() else "FAILED")
    return wlan


def sync_time():
    for _ in range(5):
        try:
            ntptime.settime()
            print("NTP synced")
            return True
        except Exception as e:
            print("NTP retry:", e)
            time.sleep(1)
    return False


wlan = connect_wifi()
if wlan.isconnected():
    sync_time()


def now():
    t = time.localtime(time.time() + UTC_OFFSET)
    return "%04d-%02d-%02d %02d:%02d:%02d" % (t[0], t[1], t[2], t[3], t[4], t[5])


# ---------------- RFID ----------------
def read_uid():
    # UID string = decimal value of each of the 5 bytes joined together
    # e.g. [195, 73, 168, 228, 198] -> "19573168228198"
    stat, _ = reader.request(reader.REQIDL)
    if stat == reader.OK:
        stat, raw = reader.anticoll()
        if stat == reader.OK:
            return "".join(str(b) for b in raw)
    return None


# ---------------- STORAGE ----------------
def save_sd(uid, s, dt):
    with open(CSV_PATH, "a") as f:
        f.write("%s,%s,%s,%s,%s\n" % (uid, s["name"], s["student_id"], s["major"], dt))


def send_firestore(uid, s, dt):
    if not wlan.isconnected():
        wlan.connect(SSID, PASSWORD)
        time.sleep(3)
        if not wlan.isconnected():
            print("Firestore skipped: no WiFi")
            return False
    gc.collect()
    f = lambda v: {"stringValue": v}
    body = {"fields": {
        "uid": f(uid),
        "name": f(s["name"]),
        "student_id": f(s["student_id"]),
        "major": f(s["major"]),
        "datetime": f(dt),
    }}
    r = None
    try:
        r = urequests.post(FIRESTORE_URL, json=body)
        ok = r.status_code == 200
        if not ok:
            print("Firestore error:", r.status_code, r.text)
        return ok
    except Exception as e:
        print("Firestore exception:", e)
        return False
    finally:
        if r:
            r.close()


# ---------------- MAIN LOOP ----------------
print("Ready. Scan a card.")
last_uid = None
last_time = 0

while True:
    uid = read_uid()
    if uid:
        # ignore the same card held on the reader for 3 s
        if uid != last_uid or time.ticks_diff(time.ticks_ms(), last_time) > 3000:
            last_uid = uid
            last_time = time.ticks_ms()
            print("UID:", uid)

            if uid in STUDENTS:
                s = STUDENTS[uid]
                dt = now()
                beep(0.3)
                save_sd(uid, s, dt)
                send_firestore(uid, s, dt)
                print("Saved:", s["name"], dt)
            else:
                print("Unknown Card")
                beep(3)
    else:
        last_uid = None
    time.sleep(0.15)
