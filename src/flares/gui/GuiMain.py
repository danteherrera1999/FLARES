import dearpygui.dearpygui as dpg
from gui.tabs.DataTab import DataTab
from gui.tabs.ConfigureTab import ConfigureTab
from gui.tabs.HardwareConfigureTab import HardwareConfigureTab
from gui.widgets.DataExplorer import DataExplorer
import multiprocessing as mp

class GuiMain():
    def __init__(self,SYSTEM_CONFIG):
        self.system_config = SYSTEM_CONFIG
        self.tabs = {}
        self.initialize_dpg()
        self.explorers = []

    def initialize_dpg(self):
        dpg.create_context() # Setup DPG environment
        dpg.create_viewport(title="FLARES",width=1000,height=1000) # Create viewport (Actual application window, all other windows exist inside of this one)
        dpg.setup_dearpygui() # "Communicates with graphics hardware to prep renderer and resources" not sure what that means specifically tbh

        with dpg.viewport_menu_bar():
            with dpg.menu(label="Tools"):
                dpg.add_menu_item(label="New Detached Plot")#callback=open_detached_plot)
                dpg.add_menu_item(label="Hardware Configuration",callback=self.handle_hardware_config_click)
                dpg.add_menu_item(label="Data Explorer",callback=self.open_data_explorer)

        with dpg.window(label="Main", tag="window_main", width=400, height=400):
            dpg.add_spacer(height=20)
            with dpg.tab_bar(label="Tab Bar",tag="tab_bar",callback=self.on_tab_change):
                self.tabs["DATA"] = DataTab(self.system_config)
                self.tabs["CONFIGURE"] = ConfigureTab(self.system_config)
                self.tabs["HARDWARE CONFIGURE"] = HardwareConfigureTab(self.system_config)
        # with dpg.theme() as main_window_theme:
        #     with dpg.theme_component(dpg.mvWindowAppItem):
        #         dpg.add_theme_color(dpg.mvThemeCol_WindowBg,(0,105,180,255),category=dpg.mvThemeCat_Core)
        # dpg.bind_item_theme("window_main",main_window_theme)
        dpg.set_primary_window("window_main", True)
        dpg.set_viewport_resize_callback(self.viewport_resize_handler)

    def open_data_explorer(self):
        new_explorer = mp.Process(target=DataExplorer().run,daemon=True)
        self.explorers.append(new_explorer)
        new_explorer.start()

    def viewport_resize_handler(self,sender, app_data):
            _, _, new_width, new_height = app_data
            
            for tab in self.tabs.values():
                tab.handle_resize(new_width, new_height)

    def handle_hardware_config_click(self):
        dpg.show_item("window_hardware_configure")
        dpg.set_value("tab_bar","window_hardware_configure")

    def on_tab_change(self):
        if dpg.get_value("tab_bar")!="window_hardware_configure":
            dpg.hide_item("window_hardware_configure")
    
    def run(self):
        dpg.show_viewport() # Displays the viewport
        while dpg.is_dearpygui_running():
            self.gui_update()
            dpg.render_dearpygui_frame() # Renders a new frame
        self.stop()

    def gui_update(self):
        for tab_name,tab_ref in self.tabs.items():
            tab_ref.update()


    def stop(self): 
        dpg.destroy_context()
        print(f"GuiMain Stopped Succesfully")