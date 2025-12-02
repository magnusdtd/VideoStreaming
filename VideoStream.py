class VideoStream:
	def __init__(self, filename):
		self.filename = filename
		try:
			self.file = open(filename, 'rb')
		except:
			raise IOError
		self.frameNum = 0
		# Auto-detect which format are dealing with:
		# - If the first 5 bytes are all digits -> "length_prefixed", it is the provided JPEG. That file has format: [5 ASCII digits giving frame length][JPEG bytes...]
		# - Otherwise, "raw_mjpeg" - it is the 1280x720 sample which concatenates JPEG images
		self.mode = 'length_prefixed'
		self.frames = None

		# Peek at the first 5 bytes to detect format.
		header = self.file.read(5)
		if not header:
			raise IOError("Empty video file")

		if header.isdigit():
			self.mode = 'length_prefixed'
			self.file.seek(0)
		else:
			self.mode = 'raw_mjpeg'
			self.file.seek(0)
			self._load_raw_mjpeg_frames()

	def _load_raw_mjpeg_frames(self):
		"""Load concatenated JPEG frames from a raw MJPEG file.

		Scan the file for JPEG SOI (0xFFD8) and EOI (0xFFD9) markers and
		treat each [SOI ... EOI] region as one frame.
		"""
		data = self.file.read()
		self.file.close()

		frames = []
		i = 0
		while True:
			# Find start of image (SOI) marker.
			start = data.find(b'\xff\xd8', i)
			if start == -1:
				break
			# Find end of image (EOI) marker.
			end = data.find(b'\xff\xd9', start)
			if end == -1:
				# Truncated last frame – stop here.
				break

			frame = data[start:end + 2]  # include EOI bytes
			frames.append(frame)
			i = end + 2

		self.frames = frames

	def nextFrame(self):
		"""Get next frame as bytes, supporting both old and new MJPEG formats."""
		if self.mode == 'length_prefixed':
			data = self.file.read(5)  # Get the frame length from the first 5 bytes
			if data:
				framelength = int(data)

				# Read the current frame
				data = self.file.read(framelength)
				self.frameNum += 1
				return data
			return b''

		# Raw MJPEG mode: frames are pre-parsed into a list.
		if self.frames is None or self.frameNum >= len(self.frames):
			return b''

		frame = self.frames[self.frameNum]
		self.frameNum += 1
		return frame
		
	def frameNbr(self):
		"""Get frame number."""
		return self.frameNum
	
	