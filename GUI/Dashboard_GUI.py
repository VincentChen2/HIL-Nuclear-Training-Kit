#Physcial Reactor Model GUI 

from tkinter import *
import socket
import threading
import tkinter as tk
from tkinter import messagebox
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import datetime as dt
import numpy as np
import sys

MAX_POINTS = 1000

class Root(Tk):
    def __init__(self):
        super(Root, self).__init__()
        self.title("Reactor/Turbine/Pressurizer Dashboard")
        self.geometry("800x480")
        self.connection_status = False

        #Start the UDP Auto-Discovery listener
        self.discovery_thread = threading.Thread(target=self.udp_responder, daemon=True)
        self.discovery_thread.start()

        #Set up memory arrays
        self.timestamps_data = []
        self.position_data = []
        self.scram_data = []
        self.reactor_power_data = []
        self.speed_data = []
        self.pressure_data = []
        self.level_data = []
        self.temperature_data = []

        #Set up popup window memory array
        self.graph_windows = []

        #Three columns that expand equally
        for i in range(3):
            self.grid_columnconfigure(i, weight=1)

        #Allow for the Reactor, Turbine, and Pressurizer frames to grow with window
        self.grid_rowconfigure(1, weight=1)

        #Create a frame for each section
        self.title_frame = Frame(self, bd=2, relief="solid")
        self.reactor_frame = Frame(self, bd=2, relief="solid")
        self.turbine_frame = Frame(self, bd=2, relief="solid")
        self.pressurizer_frame = Frame(self, bd = 2, relief="solid")
        self.title_frame.grid(row=0, column=0, sticky="nsew", columnspan=3)
        self.reactor_frame.grid(row=1, column=0, sticky="nsew", padx=5, pady=5)
        self.turbine_frame.grid(row=1, column=1, sticky="nsew", padx=5, pady=5)
        self.pressurizer_frame.grid(row=1, column=2, sticky="nsew", padx=5, pady=5)
        #Create scrollable frames
        self.reactor_content = self.create_scrollable_frame(self.reactor_frame)
        self.turbine_content = self.create_scrollable_frame(self.turbine_frame)
        self.pressurizer_content = self.create_scrollable_frame(self.pressurizer_frame)

        #Title GUI widgets
        self.dashboard_title = Label(self.title_frame, text="Reactor/Turbine/Pressurizer Dashboard", font=("Arial", 18, "bold"))
        self.dashboard_title.pack()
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
        self.reactor_title_frame = Frame(self.reactor_content)
        self.reactor_title_frame.pack(fill="x")
        self.reactor_title = Label(self.reactor_title_frame, text="Reactor Data", font=("Arial", 14, "bold", "underline"))
        self.reactor_title.pack()
        #Reactor Variables
        self.reactor_variable_frame = Frame(self.reactor_content)
        self.reactor_variable_frame.pack(fill="x")
        self.cr_postion_button = Button(
            self.reactor_variable_frame, 
            text="CR Position: ", 
            anchor="w",
            command=lambda: self.open_graph("Control Rod Position", "Position ()", self.position_data), 
            font=("Arial", 12))
        self.cr_postion_button.pack(fill="x", padx=2, pady=2)
        self.cr_scram_button = Button(
            self.reactor_variable_frame, 
            text="CR SCRAM: ", 
            anchor="w",
            command=lambda: self.open_graph("Control Rod SCRAM", "SCRAM (True/False)", self.scram_data), 
            font=("Arial", 12))
        self.cr_scram_button.pack(fill="x", padx=2, pady=2)
        self.rx_reactorpower_button = Button(
            self.reactor_variable_frame, 
            text="Reactor Power: ",
            anchor="w",
            command=lambda: self.open_graph("Reactor Power", "Power ()", self.reactor_power_data),
            font=("Arial", 12))
        self.rx_reactorpower_button.pack(fill="x", padx=2, pady=2)
        

        #Turbine GUI widgets
        #Turbine Title
        self.turbine_title_frame = Frame(self.turbine_content)
        self.turbine_title_frame.pack(fill="x")
        self.turbine_title = Label(self.turbine_title_frame, text="Turbine Data", font=("Arial", 14, "bold", "underline"))
        self.turbine_title.pack()
        #Turbine Variables
        self.turbine_varible_frame = Frame(self.turbine_content)
        self.turbine_varible_frame.pack(fill="x")
        self.tb_speed_button = Button(
            self.turbine_varible_frame, 
            text="Speed: ",
            anchor="w",
            command=lambda: self.open_graph("Turbine Speed", "Speed ()", self.speed_data),
            font=("Arial", 12))
        self.tb_speed_button.pack(fill="x", padx=2, pady=2)
        
        #Pressurizer GUI widgets
        self.pressurizer_title_frame = Frame(self.pressurizer_content)
        self.pressurizer_title_frame.pack(fill="x")
        self.pressurizer_title = Label(self.pressurizer_title_frame, text="Pressurizer Data", font=("Arial", 14, "bold", "underline"))
        self.pressurizer_title.pack()
        #Pressurizer Variables
        self.pressurizer_variable_frame = Frame(self.pressurizer_content)
        self.pressurizer_variable_frame.pack(fill="x")
        self.pz_press_button = Button(
            self.pressurizer_variable_frame, 
            text="Pressure: ", 
            anchor="w",
            command=lambda: self.open_graph("Pressurizer Pressure", "Pressure ()", self.pressure_data),
            font=("Arial", 12))
        self.pz_press_button.pack(fill="x", padx=2, pady=2)
        self.pz_level_button = Button(
            self.pressurizer_variable_frame, 
            text="Level: ",
            anchor="w",
            command=lambda: self.open_graph("Pressurizer Level", "Level ()", self.level_data), 
            font=("Arial", 12))
        self.pz_level_button.pack(fill="x", padx=2, pady=2)
        self.pz_temp_button = Button(
            self.pressurizer_variable_frame, 
            text="Temperature: ",
            anchor="w",
            command=lambda: self.open_graph("Pressurizer Temperature", "Temperature ()", self.temperature_data), 
            font=("Arial", 12))
        self.pz_temp_button.pack(fill="x", padx=2, pady=2)

        """
        #Scrollability Test####################################################
        for i in range(20):
            self.rx_reactorpower_button = Button(
                        self.reactor_variable_frame, 
                        text="Reactor Power: ",
                        anchor="w",
                        command=lambda: self.open_graph("Reactor Power", "Power ()", self.reactor_power_data),
                        font=("Arial", 12))
            self.rx_reactorpower_button.pack(fill="x", padx=2, pady=2)
            self.tb_speed_button = Button(
                        self.turbine_varible_frame, 
                        text="Speed: ",
                        anchor="w",
                        command=lambda: self.open_graph("Turbine Speed", "Speed ()", self.speed_data),
                        font=("Arial", 12))
            self.tb_speed_button.pack(fill="x", padx=2, pady=2)
            self.pz_temp_button = Button(
                        self.pressurizer_variable_frame, 
                        text="Temperature: ",
                        anchor="w",
                        command=lambda: self.open_graph("Pressurizer Temperature", "Temperature ()", self.temperature_data), 
                        font=("Arial", 12))
            self.pz_temp_button.pack(fill="x", padx=2, pady=2)
        """

        #End the process cleanly (especially with popups)
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

    #Listens for the laptop asking for our IP address
    def udp_responder(self):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(('', 5006))
            while True:
                data, addr = sock.recvfrom(1024)
                if data == b"DISCOVER_ANS_SERVER":
                    # Figure out our own local IP by connecting to an external address
                    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                    try:
                        s.connect(('8.8.8.8', 80))
                        ip = s.getsockname()[0]
                    except Exception:
                        ip = '127.0.0.1'
                    finally:
                        s.close()
                    sock.sendto(ip.encode('ascii'), addr)
        except Exception as e:
            print(f"Discovery thread error: {e}")

    #Creates a scrollable frame and a canvas to insert widgets
    def create_scrollable_frame(self, parent):

        #Canvas and scrollbar
        c = Canvas(parent, highlightthickness=0)
        scrollbar = Scrollbar(parent, orient="vertical", command=c.yview)
        c.configure(yscrollcommand=scrollbar.set)

        #Create content frame and window inside of the canvas
        content = Frame(c)
        window = c.create_window((0,0), window=content, anchor="nw")

        #Update scrollable region of content
        def update_scrollregion(_event=None):
            c.configure(scrollregion=c.bbox("all"))
        content.bind("<Configure>", update_scrollregion)

        #Content width = Canvas width
        def resize_content(event):
            c.itemconfigure(window, width = event.width)
        c.bind("<Configure>", resize_content)

        drag = {"active":False, "start_y":0, "start_offset": 0}

        def inside_canvas(widget):
            while widget is not None:
                if (widget is c) or (widget is content):
                    return True
                widget = getattr(widget, "master", None)
            return False

        def on_mousewheel(event):
            if not inside_canvas(event.widget):
                return
            #Linux: wheel up
            if getattr(event, "num", None) == 4:
                units = -1
            #Linux: wheel down
            elif getattr(event, "num", None) == 5:
                units = 1
            #Windows/macOS
            else:
                units = int(-event.delta/120)
                if units == 0 and event.delta and event.delta > 0:
                    units = -1 
                elif units == 0 and event.delta:
                    units = 1
            c.yview_scroll(units, "units")
            return "break" 

        def on_press(event):
            if inside_canvas(event.widget):
                drag["active"] = True
                drag["start_y"] = event.y_root
                drag["start_offset"] = c.canvasy(0)

        def on_drag(event):
            if not drag["active"]:
                return

            region = c.bbox("all")

            if not region:
                return
            content_height = region[3] - region[1]
            max_offset = max(0, content_height - c.winfo_height())
            offset = drag["start_offset"] + drag["start_y"] - event.y_root
            offset = max(0, min(offset, max_offset))
            c.yview_moveto(offset / max(1, content_height))

        def on_release(_event):
            drag["active"] = False

        #Global bindings let scrolling work while the pointer is over child widgets
        #Each column's hanlder ignore events belonging to the other columns.
        # add="+" preserves other application bindings
        self.bind_all("<MouseWheel>", on_mousewheel, add="+")
        self.bind_all("<Button-4>", on_mousewheel, add="+")
        self.bind_all("<Button-5>", on_mousewheel, add="+")
        self.bind_all("<ButtonPress-1>", on_press, add="+")
        self.bind_all("<B1-Motion>", on_drag, add="+")
        self.bind_all("<ButtonRelease-1>", on_release, add="+")


        c.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        return content

    
    #Establish a connection with sender.py
    def connection(self):
        try:
            self.connection_status = True
            self.start_button.config(state=tk.DISABLED)
            self.end_button.config(state=tk.NORMAL)

            # Use a TCP socket instead of a serial port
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
            # Outer loop handles multiple sequential connections
            while self.connection_status:
                try:
                    # Wait for datastream.py to connect
                    self.conn, addr = self.server_sock.accept()
                    print(f"Sender connected from {addr}")
                except Exception:
                    if not self.connection_status:
                        break
                    continue

                buffer = b""
                
                # Inner loop handles data from the current connection
                while self.connection_status:
                    try:
                        data = self.conn.recv(4096)
                    except Exception:
                        break

                    if not data:
                        print("Sender disconnected. Waiting for new connection...")
                        break # Break inner loop, go back to accept()
                        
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
            print(f"Error in read_serial thread: {e}")

    #Update dashboard values in real time periodically
    def update_values(self, values):
        try:
            #Update Simulation Time
            self.simulation_time_label.config(text=f"Simulation Time: {values[16]}", font=("Arial", 12))
            self.timestamps_data.append(values[16])
            self.timestamps_data = self.timestamps_data[-MAX_POINTS:]

            #Update Reactor Variables
            self.cr_postion_button.config(text=f"CR Position: {values[2]:.2f}", font=("Arial", 12))
            self.position_data.append(values[2])
            self.position_data = self.position_data[-MAX_POINTS:]
            self.cr_scram_button.config(text=f"CR SCRAM: {values[4]:.2f}", font=("Arial", 12))
            self.scram_data.append(values[4])
            self.scram_data = self.scram_data[-MAX_POINTS:]
            self.rx_reactorpower_button.config(text=f"Reactor Power: {values[5]:.2f}", font=("Arial", 12))
            self.reactor_power_data.append(values[5])
            self.reactor_power_data = self.reactor_power_data[-MAX_POINTS:]

            #Update Turbine Variables
            self.tb_speed_button.config(text=f"Speed: {values[14]:.2f}", font=("Arial", 12))
            self.speed_data.append(values[14])
            self.speed_data = self.speed_data[-MAX_POINTS:]

            #Update Pressurizer Variables
            self.pz_press_button.config(text=f"Pressure: {values[8]:.2f}", font=("Arial", 12))
            self.pressure_data.append(values[8])
            self.pressure_data = self.pressure_data[-MAX_POINTS:]
            self.pz_level_button.config(text=f"Level: {values[9]:.2f}", font=("Arial", 12))
            self.level_data.append(values[9])
            self.level_data = self.level_data[-MAX_POINTS:]
            self.pz_temp_button.config(text=f"Temperature: {values[10]:.2f}", font=("Arial", 12))
            self.temperature_data.append(values[10])
            self.temperature_data = self.temperature_data[-MAX_POINTS:]
        except IndexError:
            print("Recieved incomplete data line from sender.")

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
    def open_graph(self, title_name, data_name, data):

        #Create small popup window
        popup = Toplevel(self)
        self.graph_windows.append(popup)
        popup.title(f"{title_name} Graph")
        popup.geometry("780x440")

        #Create figure and single plot point
        f = plt.figure(figsize=(6,4))
        ax = f.add_subplot(1, 1, 1)
        popup.after_id = None

        canvas = FigureCanvasTkAgg(f, popup)
        canvas.get_tk_widget().pack(side="top", fill="both", expand=True)
        

        def close_graph():
            # Cancel the scheduled after_id update if the window's close button is pressed
            if popup.after_id is not None:
                popup.after_cancel(popup.after_id)
            plt.close(f)
            popup.destroy()

        close_button = Button(popup, text="Close", font=("Arial", 14), command=close_graph)
        close_button.pack(side="bottom", fill="x")

        #Periodically update the graph
        def update_plot():
            
            try:
                #Root window destroyed
                if not self.winfo_exists():
                    return

                #Popup destroyed
                if not popup.winfo_exists():
                    return
            
                ax.clear()

                #Plot the last 100 data points
                ax.plot(self.timestamps_data[-100:], data[-100:])

                ax.set_title(f"{title_name} Over Time")
                ax.set_xlabel("Time")
                ax.set_ylabel(data_name)

                f.autofmt_xdate()

                canvas.draw()

                popup.after_id = popup.after(1000, update_plot) #Every 1s
            
            except tk.TclError:
                return

        update_plot()

    #End the process cleanly (especially with popups)
    def on_closing(self):
        self.connection_status = False

        #Try closing graph windows first
        for popup in self.graph_windows[:]:
            try:
                popup.destroy()
            except:
                pass

        #Close any network connections
        if hasattr(self, "conn"):
            self.conn.close()
        if hasattr(self, "server_sock"):
            self.server_sock.close()

        self.destroy()


root = Root()

# If the script is launched with --auto, start the server immediately
if len(sys.argv) > 1 and sys.argv[1] == "--auto":
    # We use 'after' so it runs 500ms after the mainloop starts
    root.after(500, root.connection)

root.mainloop()