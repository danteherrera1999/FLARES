import csv
from datetime import datetime
from pathlib import Path
import queue
import threading
import numpy as np
import json
from flares.daq.AnalogTask import DAQ_SAMPLING_RATE


class LogManager(threading.Thread):

	def __init__(self,SYSTEM_CONFIG,daemon=True):
		super().__init__(daemon=daemon)
		self.system_config = SYSTEM_CONFIG
		self.data_queue = SYSTEM_CONFIG["data queue"]
		self.config_store = SYSTEM_CONFIG["config store"]
		self.stop_event = threading.Event()
		self.logging = False
		self.log_rate = self.config_store.get_log_sample_rate()
		self.start_index = None
		self.log_file = None
		self.csv_writer = None
		self.log_path = None
		self.channel_names = self.system_config["hardware config"].all_channels["Analog Input"]
		self.channel_indices = np.array([], dtype=int)

	def begin_log(self):
		settings = self.config_store.get_channel_settings("Analog Input")
		if len(settings) != len(self.channel_names):
			raise ValueError("Analog channel configuration does not match acquired data")
		self.channel_indices = np.array(
			[index for index, setting in enumerate(settings) if setting.enabled],
			dtype=int,
		)

		channel_io = [channel_settings.name for channel_settings in settings if channel_settings.enabled]
		channel_group = [channel_settings.group or channel_settings.parent for channel_settings in settings if channel_settings.enabled]
		channel_alias = [ channel_settings.alias or channel_settings.name for channel_settings in settings if channel_settings.enabled]

		# Generate Header
		log_started_at = datetime.now().astimezone()
		self.log_path = Path.cwd() / f"flares_log_{log_started_at:%Y%m%d_%H%M%S_%f}.csv"
		self.log_file = self.log_path.open("w", newline="", encoding="utf-8")
		self.csv_writer = csv.writer(self.log_file)
		metadata = {
			"start_time": log_started_at.isoformat(timespec="seconds"),
			"experiment_name": 'ph',
		}

		self.log_file.write("# <FLARES:META DATA>\n")
		self.log_file.write(json.dumps(metadata, indent=2)+"\n")
		self.log_file.write("# <FLARES:CHANNEL DATA>\n")
		self.csv_writer.writerow(["HARDWARE", *channel_io])
		self.csv_writer.writerow(["GROUP", *channel_group])
		self.csv_writer.writerow(["ALIAS", *channel_alias])
		self.log_file.write("# <FLARES:TEST DATA>\n")
		self.csv_writer.writerow(["time_s", *channel_alias])

		self.start_index = None
		print("Logger is now Logging")
		self.logging = True

	def end_log(self):
		if self.log_file is not None:
			self.log_file.close()
			self.log_file = None
			self.csv_writer = None
			self.start_index = None
		print("Logger is done Logging")
		self.logging = False

	def sync_config(self):
		logging = self.config_store.get_logging()
		if logging != self.logging:
			if logging:
				self.begin_log()
			else:
				self.end_log()

		log_sample_rate = self.config_store.get_log_sample_rate()
		if log_sample_rate != self.log_rate:
			self.log_rate = log_sample_rate

	def write_packet(self, packet):
		packet_size = packet.data.shape[1]
		packet_start_index = packet.packet_index * packet_size
		if self.start_index is None:
			self.start_index = packet_start_index

		stride = max(1, round(DAQ_SAMPLING_RATE / self.log_rate))
		sample_indices = packet_start_index + np.arange(packet_size)
		selected = (sample_indices - self.start_index) % stride == 0
		selected_offsets = np.flatnonzero(selected)
		if selected_offsets.size == 0:
			return

		times = (sample_indices[selected] - self.start_index) / DAQ_SAMPLING_RATE
		values = packet.data[self.channel_indices][:, selected_offsets].T
		self.csv_writer.writerows(np.column_stack((times, values)))

	def run(self):
		try:
			while not self.stop_event.is_set():
				try:
					packet = self.data_queue.get(timeout=.1)
				except queue.Empty:
					self.sync_config()
					continue

				self.sync_config()
				if self.logging:
					self.write_packet(packet)

		finally:
			self.end_log()
			self.stop()

	def stop(self):
		print(f"LogManager Stopped Succesfully")