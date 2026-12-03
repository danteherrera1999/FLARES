import csv
from pathlib import Path
from tkinter import Tk, filedialog
import dearpygui.dearpygui as dpg
import numpy as np
import json
from datetime import datetime

class DataExplorer():
    def __init__(self):
        self.data = None
        self.channel_data = None
        self.meta_data = None
        self.enabled_channels = None
        self.data_table = None
        

    def build_ui(self):
        dpg.create_context()
        dpg.create_viewport(title="Data Explorer", width=1200, height=900)
        dpg.setup_dearpygui()
        with dpg.window(label="Data Explorer", tag="data_explorer_window"):
            dpg.add_button(label="Select CSV file", callback=self.select_file)
            dpg.add_text("No data loaded", tag="data_explorer_status")
            with dpg.group(tag="main_group",horizontal=True):
                with dpg.child_window(tag="channel_tree_container",width=300):
                    dpg.add_tree_node(label="Channel Select",tag="channel_select_tree",default_open=True)
                with dpg.plot(tag="main_plot",width=800,height=800):
                    dpg.add_plot_axis(dpg.mvXAxis, label="X",tag="x_axis_main")
                    dpg.add_plot_axis(dpg.mvYAxis, label="X",tag="y_axis_main")
        dpg.show_viewport()
        dpg.set_primary_window("data_explorer_window", True)

    def run(self):
        self.build_ui()
        try:
            #self.load_test_data(r"C:\Users\divin\Documents\My Docs\FLARES\test.csv")
            while dpg.is_dearpygui_running():
                dpg.render_dearpygui_frame()

        finally:
            dpg.destroy_context()

    def select_file(self, _sender, _app_data, _user_data):
        # Uses Tk for its stock file explorer compatibility
        root = Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        try:
            selected_path = filedialog.askopenfilename(
                parent=root,
                title="Select a data file",
                filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            )
        finally:
            root.destroy()

        if not selected_path:
            dpg.set_value("data_explorer_status", "No file selected")
            return

        self.load_test_data(selected_path)

    def handle_selectable_click(self, _sender, _app_data, _user_data):
        for i,channel_name in enumerate(self.channel_data.keys()):
            self.enabled_channels[i] = dpg.get_value(f"node_{channel_name}")

        enabled_channels = np.array(list(self.channel_data.keys()))[self.enabled_channels]
        print(f"Selected Channels: {enabled_channels}")
        self.update_plot_state()

    def update_plot_data(self):
        dpg.delete_item("y_axis_main",children_only=True)
        
        time = np.ascontiguousarray(self.data_table[0])
        data = self.data_table[1:]
        for name,data in zip(self.channel_data.keys(),data):
            dpg.add_line_series(time,np.ascontiguousarray(data),tag=f"{name}_series",label=name,parent="y_axis_main",show=False)

    def update_plot_state(self):
        for name,enabled in zip(self.channel_data.keys(),self.enabled_channels):
            dpg.configure_item(f"{name}_series",show=bool(enabled))

    def regenerate_tree(self,new_channel_data):
        dpg.delete_item("channel_select_tree",children_only=True)
        new_groups = []
        for channel_name,channel_data in new_channel_data.items():
            group_name = channel_data['group']
            group_tag = f"{group_name}_node"
            if group_name not in new_groups:
                dpg.add_tree_node(label=group_name,tag=group_tag,parent="channel_select_tree")
                new_groups.append(group_name)
            new_item = dpg.add_selectable(label=channel_name,tag=f"node_{channel_name}",parent=group_tag,callback=self.handle_selectable_click)
        self.channel_data = new_channel_data
        self.enabled_channels = np.zeros(len(new_channel_data.keys())).astype(bool)
        self.update_plot_data()

    def load_test_data(self,path_str):
        path = Path(path_str)
        file_data = {}
        section = None
        try:
            with path.open("r", newline="", encoding="utf-8") as file:
                for line in file:
                    stripped = line.strip()
                    if stripped == "# <FLARES:TEST DATA>":
                        break
                    elif stripped.startswith("# <FLARES:") and stripped.endswith(">"):
                        section = stripped.strip()[10:-1]
                        file_data[section] = []
                    else:
                        file_data[section].append(stripped.strip())

                reader = csv.reader(file)
                columns = next(reader, None)
                if not columns:
                    raise ValueError("CSV file must contain a header row")
                rows = [row for row in reader if row]
                self.data_table = np.array(rows).astype(float).T

                # Process Meta Data
                
                self.meta_data = json.loads("".join(file_data["META DATA"]))
                self.meta_data["start_time"] = datetime.fromisoformat(self.meta_data["start_time"])
                dpg.set_value("data_explorer_status", f"{path.name} Loaded Successfully")

                # Process Channel Data
                channel_hardware,channel_groups,channel_aliases = [x.strip().split(',') for x in file_data["CHANNEL DATA"]]
                channel_data = {}
                for i in range(1,len(channel_hardware)):
                    channel_data[channel_aliases[i]] = {"group": channel_groups[i],
                                                        "hardware":channel_hardware[i]}
                
                self.regenerate_tree(channel_data)

        except Exception as error:
            dpg.set_value("data_explorer_status", f"Could not load {path.name}: {error}")
            raise ValueError("Could not load data")


if __name__ == "__main__":
    DataExplorer().run()
