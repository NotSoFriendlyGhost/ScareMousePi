import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from openpyxl import Workbook
import time
import tkinter as tk
from tkinter import filedialog
from tkinter import messagebox
import simpleaudio as sa
import serial
import random

filename = ''
workbook = Workbook()
sheet = workbook.active


def browse_files():
    global filename
    filename = filedialog.askopenfilename(filetypes=[('WAV Files', '*.wav*')])
    lblFile.configure(text=filename)


def check_arduino_connection():
    global arduino_connected, lblArduino

    try:
        ser = serial.Serial('COM4', 9600)
        lblArduino.configure(text='Arduino Connected')
        arduino_connected = 1
    except serial.serialutil.SerialException:
        arduino_connected = 0
        lblArduino.configure(text='Arduino Not Connected')

    lblArduino.after(1000, check_arduino_connection)


def collect_data():
    lblCollectStatus.configure(text='Collecting...')
    window.update()
    try:
        wave_obj = sa.WaveObject.from_wave_file(filename)
    except FileNotFoundError:
        tk.messagebox.showerror('Error', 'Please enter a valid file')
        lblCollectStatus.configure(text='Press Collect Data to begin')
        return
    try:
        data = serial.Serial('COM4', 9600)
    except serial.serialutil.SerialException:
        tk.messagebox.showerror('Error', 'Please connect the Arduino')
        lblCollectStatus.configure(text='Press Collect Data to begin')
        return

    play_obj = wave_obj.play()
    lstRead = []
    lstTime = []
    start = time.perf_counter()
    while play_obj.is_playing():
        lstRead.append(int(data.readline()))
        lstTime.append(time.perf_counter() - start)
        update_plot(lstTime, lstRead)
        window.update_idletasks()
        time.sleep(0.01)

    global sheet
    sheet.cell(row=1, column=1).value = 'Force (N)'
    sheet.cell(row=1, column=2).value = 'Time (s)'
    sheet.delete_rows(2, sheet.max_row)
    for x in range(len(lstRead)):
        sheet.cell(row=x + 2, column=1).value = lstRead[x]
        sheet.cell(row=x + 2, column=2).value = lstTime[x]
    lblCollectStatus.configure(text='Done Collecting')


def save_spreadsheet():
    global sheet
    file_path = filedialog.asksaveasfilename(defaultextension=".xlsx",
                                             filetypes=[("Excel files", "*.xlsx")])
    if file_path:
        workbook.save(file_path)


def update_plot(times, readings):
    ax.clear()
    ax.plot(times, readings, label='Force (N)')
    ax.set_xlabel('Time (s)')
    ax.set_ylabel('Force (N)')
    ax.set_title('Real-Time Data')
    ax.legend()
    canvas.draw()


# Create the main window
window = tk.Tk()
window.title('ScareMouse')

# Configure the main window grid
window.rowconfigure([0, 1, 2, 3, 4, 5], weight=1)
window.columnconfigure(0, weight=1)

lblTitle = tk.Label(master=window, text='Acoustic Startle Reflex', font=('Arial', 80))
lblTitle.grid(row=0, column=0)

# Enter audio file frame
frmAudio = tk.Frame(window, relief=tk.RAISED, borderwidth=5)
frmAudio.grid(row=1, column=0, sticky=tk.NSEW)
frmAudio.rowconfigure([0, 1, 2], weight=1)
frmAudio.columnconfigure(0, weight=1)
lblAudio = tk.Label(master=frmAudio, text="Audio File", font=('Arial', 15))
lblAudio.grid(row=0, column=0, sticky=tk.NSEW)
btnAudio = tk.Button(master=frmAudio, text='Browse WAV Files', font=('Arial', 15), command=browse_files, bg='gray60')
btnAudio.grid(row=1, column=0, sticky=tk.NSEW)
lblFile = tk.Label(master=frmAudio, text="No File Selected", font=('Arial', 15))
lblFile.grid(row=2, column=0, sticky=tk.NSEW)

# Arduino detector
frmArduino = tk.Frame(window, relief=tk.RAISED, borderwidth=5)
frmArduino.grid(row=2, column=0, sticky=tk.NSEW)
frmArduino.rowconfigure(0, weight=1)
frmArduino.columnconfigure(0, weight=1)
lblArduino = tk.Label(master=frmArduino, text="Arduino Not Connected", font=('Arial', 15))
lblArduino.grid(row=0, column=0, sticky=tk.NSEW)
arduino_connected = 0
check_arduino_connection()

# Collect data frame
frmCollect = tk.Frame(window, relief=tk.RAISED, borderwidth=5)
frmCollect.grid(row=3, column=0, sticky=tk.NSEW)
frmCollect.rowconfigure([0, 1], weight=1)
frmCollect.columnconfigure(0, weight=1)
btnCollect = tk.Button(master=frmCollect, text='Collect Data', font=('Arial', 15), command=collect_data, bg='gray60')
btnCollect.grid(row=0, column=0, sticky=tk.NSEW)
lblCollectStatus = tk.Label(master=frmCollect, text='Press Collect Data to begin', font=('Arial', 15))
lblCollectStatus.grid(row=1, column=0, sticky=tk.NSEW)

# Save spreadsheet frame
frmSave = tk.Frame(window, relief=tk.RAISED, borderwidth=5)
frmSave.grid(row=4, column=0, sticky=tk.NSEW)
frmSave.rowconfigure(0, weight=1)
frmSave.columnconfigure(0, weight=1)
btnSave = tk.Button(master=frmSave, text='Save Spreadsheet', font=('Arial', 15), command=save_spreadsheet, bg='gray60')
btnSave.grid(row=0, column=0, sticky=tk.NSEW)

# Plotting frame
frmPlot = tk.Frame(window, relief=tk.RAISED, borderwidth=5)
frmPlot.grid(row=5, column=0, sticky=tk.NSEW)
frmPlot.rowconfigure(0, weight=1)
frmPlot.columnconfigure(0, weight=1)

fig = Figure(figsize=(5, 4), dpi=100)
ax = fig.add_subplot(111)
canvas = FigureCanvasTkAgg(fig, master=frmPlot)
canvas.draw()
canvas.get_tk_widget().grid(row=0, column=0, sticky=tk.NSEW)

# Run the Tkinter event loop
window.mainloop()
