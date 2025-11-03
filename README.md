# 🐭 ScareMouse Pi

**ScareMouse Pi** is the software and GUI interface for the ScareMouse research platform — a system developed to measure and analyze startle reflexes in mice for tinnitus studies at **Loyola University Chicago**.  
Running on a **Raspberry Pi**, this program coordinates audio playback, serial data collection from the Arduino module, and real-time visualization of the results.

---

## ⚙️ Overview

When a sound stimulus is played, ScareMouse Pi records synchronized force data from the Arduino’s load-cell readings.  
The interface allows researchers to:
- Control playback of startle-triggering audio files  
- View live data from the experiment  
- Save and export readings for later analysis  

---

## 🧩 Features

- **Graphical Interface:** Python-based touchscreen GUI optimized for the Raspberry Pi  
- **Serial Integration:** Communicates with the ScareMouse Arduino via USB  
- **Audio Synchronization:** Ensures precise timing between sound playback and recorded data  
- **Data Logging:** Stores readings in CSV or text formats for post-processing  
- **Modular Design:** Can be adapted to other behavioral or reflex-measurement setups  

---

## 💻 Tech Stack

| Component | Purpose |
|------------|----------|
| **Language** | Python 3 |
| **Frameworks** | Tkinter for GUI, PySerial for serial comms, Matplotlib for visualization |
| **Hardware** | Raspberry Pi 4 B (or compatible), USB connection to Arduino, external speaker |

---

## 🔬 Research Context

This project was created under the mentorship of **Professor Wei-Ming Yu** at **Loyola University Chicago**.  
It provides a **data-driven approach** to evaluating tinnitus treatments by quantifying mouse startle reflexes in response to controlled stimuli — bridging hardware sensing and analytical visualization.

---

## 🗂 Repository Structure

```text
ScareMousePi/
├── main.py                 # GUI entry point
├── serial_handler.py       # Serial communication logic
├── data_logger.py          # Handles saving and formatting data
├── requirements.txt        # Python dependencies
├── README.md
└── /media                  # Audio files for playback
