import threading
import numpy as np



class ConfigStore(threading.Thread):

    def __init__(self,SYSTEM_CONFIG):
        self.system_config = SYSTEM_CONFIG
        self.lock = threading.Lock()
        self.n_config = -1
        self.stored_config = {}
        self.logging = False
        self.log_sample_rate = 100
        self.modules = SYSTEM_CONFIG["hardware config"].modules
        self.clear_config()

    def clear_config(self):
        with self.lock:
            self.stored_config = {"module info":{}}
            for module in self.modules:
                channel_info = [ChannelConfig(channel,module) for channel in module.channels]
                self.stored_config["module info"][module] = channel_info
                # n = sum(np.array([module.name in name for name in self.stored_config["module info"].keys()]))
                # if n ==0:
                #     self.stored_config["module info"][module.name] = channel_info
                # else:
                #     self.stored_config["module info"][f"{module.name}_{n+1}"]=channel_info
            self.n_config += 1

    def update(self,NEW_CONFIG):
        with self.lock:
            for module,new_channel_info in NEW_CONFIG.items():
                for channelElement, new_info in zip(self.stored_config['module info'][module],new_channel_info):
                    channelElement.update(new_info)
            self.n_config += 1

    def get_log_sample_rate(self):
        with self.lock:
            return self.log_sample_rate

    def set_log_sample_rate(self,new_rate):
        with self.lock:
            self.log_sample_rate = new_rate

    def get_logging(self):
        with self.lock:
            return self.logging

    def get_n_config(self):
        with self.lock:
            return self.n_config

    def get_stored_config(self):
        with self.lock:
            return self.stored_config

    def get_channel_settings(self, io_type):
        with self.lock:
            return [
                (channel.name, channel.alias, channel.enabled)
                for module in self.modules if module.io_type == io_type
                for channel in self.stored_config["module info"][module]
            ]

    def log_start(self):
        with self.lock:
            self.logging = True

    def log_stop(self):
        with self.lock:
            self.logging = False

class ChannelConfig:

    def __init__(self,CHANNEL,MODULE):
        self.name = CHANNEL
        self.type = MODULE.ptype
        self.parent = MODULE.name
        self.alias = ""
        self.group = ""
        self.enabled = False

    def __repr__(self):
        return str({"name":self.name,
                "parent":self.parent,
                "type":self.type,
                "alias":self.alias,
                "group":self.group,
                "enabled":self.enabled})

    def update(self,NEW_INFO):
        self.group = NEW_INFO["group"]
        self.alias = NEW_INFO["alias"]
        self.enabled = NEW_INFO["enabled"]
