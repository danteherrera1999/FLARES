import csv
from datetime import datetime
from pathlib import Path
import queue
import threading
import numpy as np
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
			[index for index, (_, _, enabled) in enumerate(settings) if enabled],
			dtype=int,
		)
		channel_headers = [
			alias or name
			for name, alias, enabled in settings if enabled
		]
		self.log_path = Path.cwd() / f"flares_log_{datetime.now():%Y%m%d_%H%M%S_%f}.csv"
		self.log_file = self.log_path.open("w", newline="", encoding="utf-8")
		self.csv_writer = csv.writer(self.log_file)
		self.csv_writer.writerow(["time_s", *channel_headers])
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

	def _sync_config(self):
		logging = self.config_store.get_logging()
		if logging != self.logging:
			if logging:
				self.begin_log()
			else:
				self.end_log()

		log_sample_rate = self.config_store.get_log_sample_rate()
		if log_sample_rate != self.log_rate:
			self.log_rate = log_sample_rate

	def _write_packet(self, packet):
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
					self._sync_config()
					continue

				self._sync_config()
				if self.logging:
					self._write_packet(packet)

		finally:
			self.end_log()
			self.stop()

	def stop(self):
		print(f"LogManager Stopped Succesfully")