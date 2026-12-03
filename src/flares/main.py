from daq.DaqManager import DaqManager
from gui.GuiMain import GuiMain
from data.PlotBuffer import PlotBuffer
from flares.daq.HardwareConfig import HardwareConfig
from flares.config.ConfigStore import ConfigStore
from flares.logger.LogManager import LogManager
import nidaqmx
import numpy as np
import queue

if __name__ == "__main__":
    config={
        "hardware config": HardwareConfig(),
            "data queue": queue.Queue(), 
            "plot buffer": PlotBuffer(),
            }
    
    
    config["config store"]= ConfigStore(config)
    
    
    my_daq_manager = DaqManager(config)
    my_log_manager = LogManager(config)
    
    my_gui = GuiMain(config)
    
    my_daq_manager.start()
    my_log_manager.start()
    try:
        my_gui.run()
    finally:
        my_daq_manager.stop_event.set()
        my_log_manager.stop_event.set()
        my_daq_manager.join()
        my_log_manager.join()