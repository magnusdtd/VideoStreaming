from tkinter import *
import tkinter.messagebox as tkMessageBox
from uu import encode
from PIL import Image, ImageTk
from io import BytesIO
import socket, threading, sys, traceback, os
import time
import queue

from RtpPacket import RtpPacket

CACHE_FILE_NAME = "cache-"
CACHE_FILE_EXT = ".jpg"

class Client:
	INIT = 0
	READY = 1
	PLAYING = 2
	state = INIT
	
	SETUP = 0
	PLAY = 1
	PAUSE = 2
	TEARDOWN = 3
	
	FPS = 20
	N = 100 # = QUEUE MAXIMUM SIZE
	QUEUE_REFILL_THRESHOLD = 90
	
	# Initiation..
	def __init__(self, master, serveraddr, serverport, rtpport, filename):
		self.master = master
		self.master.protocol("WM_DELETE_WINDOW", self.handler)
		self.createWidgets()
		self.serverAddr = serveraddr
		self.serverPort = int(serverport)
		self.rtpPort = int(rtpport)
		self.fileName = filename
		self.rtspSeq = 0
		self.sessionId = 0
		self.requestSent = -1
		self.teardownAcked = 0
		self.connectToServer()
		self.frameNbr = 0
		
		# Client-side caching: Frame queue with max size N
		self.frameQueue = queue.Queue(maxsize=self.N)
		
		# Threading events and flags
		self.playEvent = threading.Event()
		self.playEvent.clear()
		self.rtpReceiverThread = None
		self.uiConsumerThread = None
		self.queueMonitorThread = None
		
		# State tracking for buffering/playing
		self.isBuffering = False 
		self.isPlaying = False
		self.serverPlaying = False 
		
	def createWidgets(self):
		"""Build GUI."""
		# Create Setup button
		self.setup = Button(self.master, width=20, padx=3, pady=3)
		self.setup["text"] = "Setup"
		self.setup["command"] = self.setupMovie
		self.setup.grid(row=1, column=0, padx=2, pady=2)
		
		# Create Play button		
		self.start = Button(self.master, width=20, padx=3, pady=3)
		self.start["text"] = "Play"
		self.start["command"] = self.playMovie
		self.start.grid(row=1, column=1, padx=2, pady=2)
		
		# Create Pause button			
		self.pause = Button(self.master, width=20, padx=3, pady=3)
		self.pause["text"] = "Pause"
		self.pause["command"] = self.pauseMovie
		self.pause.grid(row=1, column=2, padx=2, pady=2)
		
		# Create Teardown button
		self.teardown = Button(self.master, width=20, padx=3, pady=3)
		self.teardown["text"] = "Teardown"
		self.teardown["command"] =  self.exitClient
		self.teardown.grid(row=1, column=3, padx=2, pady=2)
		
		# Create a label to display the movie
		self.label = Label(self.master, height=19)
		self.label.grid(row=0, column=0, columnspan=4, sticky=W+E+N+S, padx=5, pady=5)

		# Create a label to show buffering state/messages
		self.msg_label = Label(self.master, text="", font=("Arial", 12), fg="blue")
		self.msg_label.grid(row=2, column=0, columnspan=4, sticky=W, padx=8, pady=3)

	def setupMovie(self):
		"""Setup button handler."""
		if self.state == self.INIT:
			self.sendRtspRequest(self.SETUP)
	
	def exitClient(self):
		"""Teardown button handler."""
		# Stop all threads
		self.isPlaying = False
		self.isBuffering = False
		self.playEvent.set()
		
		# Send teardown request
		self.sendRtspRequest(self.TEARDOWN)
		
		# Clean up: clear the queue
		try:
			while not self.frameQueue.empty():
				try:
					self.frameQueue.get_nowait()
				except queue.Empty:
					pass
		except:
			pass
		
		self.master.destroy() # Close the gui window

	def pauseMovie(self):
		"""Pause button handler."""
		if self.state == self.PLAYING:
			# Stop UI display but continue buffering
			self.isPlaying = False
			# Note: Buffering continues in background until queue reaches N
			# The queue monitor will send PAUSE to server when queue is full
	
	def playMovie(self):
		"""Play button handler."""
		if self.state == self.READY:
			# Remove pre-buffering message if present
			if hasattr(self, 'msg_label'):
				self.msg_label.config(text="")
			# Start UI consumer thread to display frames from queue
			if self.uiConsumerThread is None or not self.uiConsumerThread.is_alive():
				self.isPlaying = True
				self.uiConsumerThread = threading.Thread(target=self.uiConsumer)
				self.uiConsumerThread.daemon = True
				self.uiConsumerThread.start()
			
			# Start queue monitor thread if not already running
			if self.queueMonitorThread is None or not self.queueMonitorThread.is_alive():
				self.queueMonitorThread = threading.Thread(target=self.monitorQueue)
				self.queueMonitorThread.daemon = True
				self.queueMonitorThread.start()
	
	def listenRtp(self):		
		"""Listen for RTP packets."""
		# Reassembly state for fragmented frames
		self.expectedSeq = None
		self.currentFrameTimestamp = None
		self.currentFrameBuffer = bytearray()

		while True:
			try:
				data = self.rtpSocket.recv(20480)
				if data:
					rtpPacket = RtpPacket()
					rtpPacket.decode(data)
					
					seqNum = rtpPacket.seqNum()
					timestamp = rtpPacket.timestamp()
					marker = rtpPacket.marker()

					print("Current Seq Num: " + str(seqNum))

					# Initialize expected sequence on first packet
					if self.expectedSeq is None:
						self.expectedSeq = seqNum

					# Detect gaps and discard partially built frame if there is loss
					if seqNum != self.expectedSeq:
						# Gap detected – drop any in-progress frame to avoid corrupt image
						self.currentFrameBuffer = bytearray()
						self.currentFrameTimestamp = None
						# Move expected sequence forward to the newly received one
						self.expectedSeq = seqNum

					# New frame started (timestamp change)
					if self.currentFrameTimestamp is None or timestamp != self.currentFrameTimestamp:
						self.currentFrameTimestamp = timestamp
						self.currentFrameBuffer = bytearray()

					# Append fragment payload
					self.currentFrameBuffer.extend(rtpPacket.getPayload())

					# When marker bit is set, this is the last fragment of the frame
					if marker == 1 and self.currentFrameBuffer:
						self.frameNbr += 1
						
						# Store frame data directly in queue
						frameData = bytes(self.currentFrameBuffer)
						
						# Push frame data to queue, blocks if queue is full.
						try:
							self.frameQueue.put(frameData, timeout=1.0)
							print(f"Frame {self.frameNbr} added to queue. Queue size: {self.frameQueue.qsize()}")
						except queue.Full:
							print(f"Queue full! Dropping frame {self.frameNbr}")
						
						self.currentFrameBuffer = bytearray()
						self.currentFrameTimestamp = None

					# Expect the next sequence number
					self.expectedSeq = seqNum + 1
			except socket.timeout:
				# Timeout is normal, continue listening
				continue
			except:
				# Stop listening upon requesting PAUSE or TEARDOWN
				if self.playEvent.isSet(): 
					break
				
				# Upon receiving ACK for TEARDOWN request,
				# close the RTP socket
				if self.teardownAcked == 1:
					self.rtpSocket.shutdown(socket.SHUT_RDWR)
					self.rtpSocket.close()
					break
					
	def uiConsumer(self):
		"""UI consumer thread that displays frames from queue."""
		minFrameInterval = 1.0 / self.FPS
		lastFrameTime = time.time()
		while self.isPlaying:
			try:
				# Calculate when the next frame should be displayed
				now = time.time()
				timeSinceLast = now - lastFrameTime
				if timeSinceLast < minFrameInterval:
					time.sleep(minFrameInterval - timeSinceLast)
				lastFrameTime = time.time()

				# Get frame data from queue (blocks if queue is empty)
				frameData = self.frameQueue.get(timeout=0.1)
				
				# Update UI on main thread
				self.master.after(0, lambda f=frameData: self.updateMovie(f))
				
				# Mark task as done
				self.frameQueue.task_done()
			except queue.Empty:
				# Queue is empty, continue waiting
				continue
			except:
				# Error or stopped playing
				break
	
	def monitorQueue(self):
		"""Monitor queue size and manage PLAY/PAUSE requests to server."""
		checkInterval = 0.1
		while self.isBuffering or self.isPlaying:
			try:
				queueSize = self.frameQueue.qsize()
				
				# If pre-buffering, show message
				if self.isBuffering and hasattr(self, 'msg_label'):
					msg = ""
					if queueSize >= self.N:
						msg = ""
					else:
						msg = f"Pre-buffering... ({queueSize}/{self.N} frames)"
					self.master.after(0, lambda m=msg: self.msg_label.config(text=m))

				# If queue reaches max size and server is playing, send PAUSE
				if queueSize >= self.N and self.serverPlaying:
					print(f"Queue full ({queueSize}), sending PAUSE to server")
					self.sendRtspRequest(self.PAUSE)
					# Note: serverPlaying will be updated in parseRtspReply
				
				# If queue drops below refill threshold and server is not playing, send PLAY
				# Allow refill when in READY or PLAYING state (buffering can happen in both)
				elif queueSize < self.QUEUE_REFILL_THRESHOLD and not self.serverPlaying and (self.state == self.READY or self.state == self.PLAYING):
					print(f"Queue low ({queueSize}), sending PLAY to server")
					self.sendRtspRequest(self.PLAY)
					# Note: serverPlaying will be updated in parseRtspReply
				
				time.sleep(checkInterval)
			except:
				break
	
	def writeFrame(self, data):
		"""Write the received frame to a temp image file. Return the image file."""
		cachename = CACHE_FILE_NAME + str(self.sessionId) + CACHE_FILE_EXT
		file = open(cachename, "wb")
		file.write(data)
		file.close()
		
		return cachename
	
	def updateMovie(self, frameData):
		"""Update the image file as video frame in the GUI."""
		image = Image.open(BytesIO(frameData))
		photo = ImageTk.PhotoImage(image)
		self.label.configure(image = photo, height=288) 
		self.label.image = photo

	def connectToServer(self):
		"""Connect to the Server. Start a new RTSP/TCP session."""
		self.rtspSocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
		try:
			self.rtspSocket.connect((self.serverAddr, self.serverPort))
		except:
			tkMessageBox.showwarning('Connection Failed', 'Connection to \'%s\' failed.' %self.serverAddr)
	
	def sendRtspRequest(self, requestCode):
		"""Send RTSP request to the server."""	
		#-------------
		# TO COMPLETE
		#-------------
		
		# Setup request
		if requestCode == self.SETUP and self.state == self.INIT:
			threading.Thread(target=self.recvRtspReply).start()
			# Update RTSP sequence number.
			self.rtspSeq += 1
			
			# Write the RTSP request to be sent.
			request = f"SETUP {self.fileName} RTSP/1.0\nCSeq: {self.rtspSeq}\nTransport: RTP/UDP client_port {self.rtpPort}\n"
			
			# Keep track of the sent request.
			self.requestSent = self.SETUP
		
		# Play request
		# Allow PLAY when READY (normal case) or when already PLAYING (queue monitor refill)
		elif requestCode == self.PLAY and (self.state == self.READY or self.state == self.PLAYING):
			# Update RTSP sequence number.
			self.rtspSeq += 1
			
			# Write the RTSP request to be sent.
			request = f"PLAY {self.fileName} RTSP/1.0\nCSeq: {self.rtspSeq}\nSession: {self.sessionId}\n"
			
			# Keep track of the sent request.
			self.requestSent = self.PLAY
		
		# Pause request
		# Allow PAUSE when PLAYING (normal case) or when READY (queue monitor pause)
		elif requestCode == self.PAUSE and (self.state == self.PLAYING or self.state == self.READY):
			# Update RTSP sequence number.
			self.rtspSeq += 1
			
			# Write the RTSP request to be sent.
			request = f"PAUSE {self.fileName} RTSP/1.0\nCSeq: {self.rtspSeq}\nSession: {self.sessionId}\n"
			
			# Keep track of the sent request.
			self.requestSent = self.PAUSE
			
		# Teardown request
		elif requestCode == self.TEARDOWN and not self.state == self.INIT:
			# Update RTSP sequence number.
			self.rtspSeq += 1
			
			# Write the RTSP request to be sent.
			request = f"TEARDOWN {self.fileName} RTSP/1.0\nCSeq: {self.rtspSeq}\nSession: {self.sessionId}\n"
			
			# Keep track of the sent request.
			self.requestSent = self.TEARDOWN
		else:
			return
		
		# Send the RTSP request using rtspSocket.
		encoded_request = request.encode()
		self.rtspSocket.send(encoded_request)
		
		print('\nData sent:\n' + request)
	
	def recvRtspReply(self):
		"""Receive RTSP reply from the server."""
		while True:
			reply = self.rtspSocket.recv(1024)
			
			if reply: 
				self.parseRtspReply(reply.decode("utf-8"))
			
			# Close the RTSP socket upon requesting Teardown
			if self.requestSent == self.TEARDOWN:
				self.rtspSocket.shutdown(socket.SHUT_RDWR)
				self.rtspSocket.close()
				break
	
	def parseRtspReply(self, data):
		"""Parse the RTSP reply from the server."""
		lines = data.split('\n')
		seqNum = int(lines[1].split(' ')[1])
		
		# Process only if the server reply's sequence number is the same as the request's
		if seqNum == self.rtspSeq:
			session = int(lines[2].split(' ')[1])
			# New RTSP session ID
			if self.sessionId == 0:
				self.sessionId = session
			
			# Process only if the session ID is the same
			if self.sessionId == session:
				if int(lines[0].split(' ')[1]) == 200: 
					if self.requestSent == self.SETUP:
						#-------------
						# TO COMPLETE
						#-------------
						# Update RTSP state.
						self.state = self.READY
						
						# Open RTP port.
						self.openRtpPort()
						
						# Start pre-buffering: automatically send PLAY to start receiving frames
						# This will buffer frames in the queue up to N
						self.isBuffering = True
						# Show buffering message
						if hasattr(self, 'msg_label'):
							self.master.after(0, lambda: self.msg_label.config(text=f"Pre-buffering... (0/{self.N} frames)"))
						self.sendRtspRequest(self.PLAY) 
					elif self.requestSent == self.PLAY:
						self.state = self.PLAYING
						self.serverPlaying = True

						# Remove pre-buffering message if present and playing starts
						if hasattr(self, 'msg_label') and self.isBuffering is True and self.isPlaying is True:
							self.master.after(0, lambda: self.msg_label.config(text=""))
						# Start RTP receiver thread if not already running
						if self.rtpReceiverThread is None or not self.rtpReceiverThread.is_alive():
							self.rtpReceiverThread = threading.Thread(target=self.listenRtp)
							self.rtpReceiverThread.daemon = True
							self.rtpReceiverThread.start()
						
						# Start queue monitor thread if not already running
						if self.queueMonitorThread is None or not self.queueMonitorThread.is_alive():
							self.queueMonitorThread = threading.Thread(target=self.monitorQueue)
							self.queueMonitorThread.daemon = True
							self.queueMonitorThread.start()
						
					elif self.requestSent == self.PAUSE:
						self.state = self.READY
						self.serverPlaying = False
						
						# The RTP receiver thread continues running (it will block on recv)
						# We don't stop it, just pause the server from sending
					elif self.requestSent == self.TEARDOWN:
						self.state = self.INIT
						
						# Flag the teardownAcked to close the socket.
						self.teardownAcked = 1 
	
	def openRtpPort(self):
		"""Open RTP socket binded to a specified port."""
		#-------------
		# TO COMPLETE
		#-------------
		# Create a new datagram socket to receive RTP packets from the server
		self.rtpSocket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
		
		# Set the timeout value of the socket to 0.5sec
		self.rtpSocket.settimeout(0.5)
		
		try:
			# Bind the socket to the address using the RTP port given by the client user
			self.rtpSocket.bind(('', self.rtpPort))
		except:
			tkMessageBox.showwarning('Unable to Bind', 'Unable to bind PORT=%d' %self.rtpPort)

	def handler(self):
		"""Handler on explicitly closing the GUI window."""
		self.pauseMovie()
		if tkMessageBox.askokcancel("Quit?", "Are you sure you want to quit?"):
			self.exitClient()
		else: # When the user presses cancel, resume playing.
			self.playMovie()
