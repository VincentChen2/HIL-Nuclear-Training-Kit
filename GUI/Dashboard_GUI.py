#Physcial Reactor Model GUI 

from tkinter import *
#from sense_hat import SenseHat

#sense = SenseHat()


class Root(Tk):
    def __init__(self):
        super(Root, self).__init__()
        self.title("Reactor/Turbine/Pressurizer Dashboard")
        self.geometry("800x480")

        #Three colums that expand equally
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

        #Reactor GUI widgets
        self.reactor_title = Label(self.reactor_frame, text="Reactor Data", font=("Arial", 14, "bold", "underline"))
        self.reactor_title.pack()
        self.cr_postion_label = Label(self.reactor_frame, text="Position: ", font=("Arial", 12))
        self.cr_postion_label.pack(anchor="w")
        self.cr_scram_label = Label(self.reactor_frame, text="SCRAM: ", font=("Arial", 12))
        self.cr_scram_label.pack(anchor="w")
        self.cr_scram_label = Label(self.reactor_frame, text="Reactor Power: ", font=("Arial", 12))
        self.cr_scram_label.pack(anchor="w")
        

        #Turbine GUI widgets
        self.turbine_title = Label(self.turbine_frame, text="Turbine Data", font=("Arial", 14, "bold", "underline"))
        self.turbine_title.pack()
        self.tb_speed_label = Label(self.turbine_frame, text="Speed: ", font=("Arial", 12))
        self.tb_speed_label.pack(anchor="w")
        
        #Pressurizer GUI widgets
        self.pressurizer_title = Label(self.pressurizer_frame, text="Pressurizer Data", font=("Arial", 14, "bold", "underline"))
        self.pressurizer_title.pack()
        self.pz_press_label = Label(self.pressurizer_frame, text="Pressure: ", font=("Arial", 12))
        self.pz_press_label.pack(anchor="w")
        self.pz_level_label = Label(self.pressurizer_frame, text="Level: ", font=("Arial", 12))
        self.pz_level_label.pack(anchor="w")
        self.pz_temp_label = Label(self.pressurizer_frame, text="Temperature: ", font=("Arial", 12))
        self.pz_temp_label.pack(anchor="w")
        
        #self.entry = Entry(self, width=15)
        #self.entry.grid(row=1, column=1, pady=20)
        
        #self.button = Button(self, text="Display", command=self.display)
        #self.button.grid(row=1, column=2, pady=20, padx=10)
    
    def display(self):
        pass
        #self.input = self.entry.get()
        #sense.show_letter(self.input[0])

root = Root()
root.mainloop()

