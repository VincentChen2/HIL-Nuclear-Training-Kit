#Physcial Reactor Model GUI 

from tkinter import *
import serial
import threading
import tkinter as tk
from tkinter import messagebox
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import datetime as dt
import numpy as np
import sys

class Root(Tk):
    def __init__(self):
        super(Root, self).__init__()
        self.title("Reactor/Turbine/Pressurizer Dashboard")
        self.geometry("800x480")
        self.connection_status = False

        #Set up memory arrays
        self.timestamps_data = []
        self.position_data = []
        self.scram_data = []
        self.reactor_power_data = []
        self.speed_data = []
        self.pressure_data = []
        self.level_data = []
        self.temperature_data = []

        #Three columns that expand equally
        for i in range(3):
            self.grid_columnconfigure(i, weight=1)

        #Create a frame for each section
        self.title_frame = Frame(self, bd=2, relief="solid")
        self.reactor_frame = Frame(self, bd=2, relief="solid")
        self.turbine_frame = Frame(self, bd=2, relief="solid")
        self.pressurizer_frame = Frame(self, bd = 2, relief="solid")

        self.title_frame.grid(row=0, column=0, sticky="nsew", columnspan=3)
        self.reactor_frame.grid(row=1, column=0, sticky="nsew", padx=5, pady=5)
        self.turbine_frame.grid(row=1, column=1, sticky="nsew", padx=5, pady=5)
        self.pressurizer_frame.grid(row=1, column=2, sticky="nsew", padx=5, pady=5)

        #Title GUI widgets
        self.title = Label(self.title_frame, text="Reactor/Turbine/Pressurizer Dashboard", font=("Arial", 18, "bold"))
        self.title.pack()
        self.simulation_time_label = Label(self.title_frame, text="Simulation Time: 00:00:00", font=("Arial", 12))
        self.simulation_time_label.pack()
        #Buttons
        self.button_frame = Frame(self.title_frame)
        self.button_frame.pack()
        self.start_button = Button(self.button_frame, text="Start Connection", command=self.connection)
        self.start_button.pack(side="left", padx=5)
        self.end_button = Button(self.button_frame, text="End Connection", command=self.end_connection)
        self.end_button.pack(side="left", padx=5)
        self.end_button.config(state=tk.DISABLED)

        #Reactor GUI widgets
        #Reactor Title
        self.reactor_title_frame = Frame(self.reactor_frame)
        self.reactor_title_frame.pack(fill="x")
        self.reactor_title = Label(self.reactor_title_frame, text="Reactor Data", font=("Arial", 14, "bold", "underline"))
        self.reactor_title.pack()
        #Reactor Variables
        self.reactor_variable_frame = Frame(self.reactor_frame)
        self.reactor_variable_frame.pack(fill="x")
        self.cr_postion_label = Label(self.reactor_variable_frame, text="Position: ", font=("Arial", 12))
        self.cr_postion_label.pack(anchor="w")
        self.cr_scram_label = Label(self.reactor_variable_frame, text="SCRAM: ", font=("Arial", 12))
        self.cr_scram_label.pack(anchor="w")
        self.rx_reactorpower_label = Label(self.reactor_variable_frame, text="Reactor Power: ", font=("Arial", 12))
        self.rx_reactorpower_label.pack(anchor="w")
        
        #Turbine GUI widgets
        #Turbine Title
        self.turbine_title_frame = Frame(self.turbine_frame)
        self.turbine_title_frame.pack(fill="x")
        self.turbine_title = Label(self.turbine_title_frame, text="Turbine Data", font=("Arial", 14, "bold", "underline"))
        self.turbine_title.pack()
        #Turbine Variables
        self.turbine_varible_frame = Frame(self.turbine_frame)
        self.turbine_varible_frame.pack(fill="x")
        self.tb_speed_label = Label(self.turbine_varible_frame, text="Speed: ", font=("Arial", 12))
        self.tb_speed_label.pack(anchor="w")
        
        #Pressurizer GUI widgets
        self.pressurizer_title_frame = Frame(self.pressurizer_frame)
        self.pressurizer_title_frame.pack(fill="x")
        self.pressurizer_title = Label(self.pressurizer_title_frame, text="Pressurizer Data", font=("Arial", 14, "bold", "underline"))
        self.pressurizer_title.pack()
        #Pressurizer Variables
        self.pressurizer_variable_frame = Frame(self.pressurizer_frame)
        self.pressurizer_variable_frame.pack(fill="x")
        self.pz_press_label = Label(self.pressurizer_variable_frame, text="Pressure: ", font=("Arial", 12))
        self.pz_press_label.pack(anchor="w")
        self.pz_level_label = Label(self.pressurizer_variable_frame, text="Level: ", font=("Arial", 12))
        self.pz_level_label.pack(anchor="w")
        self.pz_temp_label = Label(self.pressurizer_variable_frame, text="Temperature: ", font=("Arial", 12))
        self.pz_temp_label.pack(anchor="w")
    
    #Establish a connection with sender.py
    def connection(self):
        try:
            self.connection_status = True
            self.start_button.config(state=tk.DISABLED)
            self.end_button.config(state=tk.NORMAL)

            # Use a TCP socket instead of a serial port
            import socket
            self.server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_sock.bind(("0.0.0.0", 5005))
            self.server_sock.listen(1)
            print("GUI listening on port 5005...")

            # We accept the connection inside the thread to avoid freezing the GUI
            self.serial_thread = threading.Thread(target=self.read_serial, daemon=True)
            self.serial_thread.start()
        except Exception as e:
            messagebox.showinfo("Connection Failed", f"Error: {e}")
            self.connection_status = False
            self.start_button.config(state=tk.NORMAL)
            self.end_button.config(state=tk.DISABLED)

    #Read lines of serial at a time
    def read_serial(self):
        try:
            # Wait for datastream.py to connect
            self.conn, addr = self.server_sock.accept()
            print(f"Sender connected from {addr}")
            buffer = b""
            
            while self.connection_status:
                data = self.conn.recv(4096)
                if not data:
                    break
                buffer += data
                
                while b"\n" in buffer:
                    line_bytes, buffer = buffer.split(b"\n", 1)
                    line = line_bytes.decode('ascii').strip()
                    
                    if not line:
                        continue

                    values = []
                    for i in line.split(","):
                        values.append(float(i))

                    # Update GUI safely from the thread
                    self.after(0, self.update_values, values)

        except Exception as e:
            print(f"Error: {e}")

    #Update dashboard values in real time periodically
    def update_values(self, values):
        try:
            #Update Simulation Time
            self.simulation_time_label.config(text=f"Simulation Time: {values[16]:.2f}", font=("Arial", 12))
            self.timestamps_data.append(values[16])

            #Update Reactor Variables
            self.cr_postion_label.config(text=f"Position: {values[2]:.2f}", font=("Arial", 12))
            self.position_data.append(values[2])
            self.cr_scram_label.config(text=f"SCRAM: {values[4]:.2f}", font=("Arial", 12))
            self.scram_data.append(values[4])
            self.rx_reactorpower_label.config(text=f"Reactor Power: {values[5]:.2f}", font=("Arial", 12))
            self.reactor_power_data.append(values[5])

            #Update Turbine Variables
            self.tb_speed_label.config(text=f"Speed: {values[14]:.2f}", font=("Arial", 12))
            self.speed_data.append(values[14])

            #Update Pressurizer Variables
            self.pz_press_label.config(text=f"Pressure: {values[8]:.2f}", font=("Arial", 12))
            self.pressure_data.append(values[8])
            self.pz_level_label.config(text=f"Level: {values[9]:.2f}", font=("Arial", 12))
            self.level_data.append(values[9])
            self.pz_temp_label.config(text=f"Temperature: {values[10]:.2f}", font=("Arial", 12))
            self.temperature_data.append(values[10])
        except IndexError:
            print("Received incomplete data line from sender.")

    #End a connection with a simulator
    def end_connection(self):
        self.connection_status = False
        self.start_button.config(state=tk.NORMAL)
        self.end_button.config(state=tk.DISABLED)

        if hasattr(self, "conn"):
            self.conn.close()
        if hasattr(self, "server_sock"):
            self.server_sock.close()

    #Display the graph of a given value over time
    def open_graph(self, title, data):
        popup = Toplevel(self)
        popup.title(title)
        popup.geometry("600x400")



root = Root()

# If the script is launched with --auto, start the server immediately
if len(sys.argv) > 1 and sys.argv[1] == "--auto":
    # We use 'after' so it runs 500ms after the mainloop starts
    root.after(500, root.connection)

root.mainloop()