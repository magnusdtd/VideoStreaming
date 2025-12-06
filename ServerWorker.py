from random import randint
import sys, traceback, threading, socket
from time import time

from VideoStream import VideoStream
from RtpPacket import RtpPacket

class ServerWorker:
	SETUP = 'SETUP'
	PLAY = 'PLAY'
	PAUSE = 'PAUSE'
	TEARDOWN = 'TEARDOWN'
	
	INIT = 0
	READY = 1
	PLAYING = 2
	state = INIT

	OK_200 = 0
	FILE_NOT_FOUND_404 = 1
	CON_ERR_500 = 2

	# Approximate MTU for RTP payload (bytes)
	MAX_RTP_PAYLOAD = 1200
	# Base frame interval in seconds (initial ~20 fps).
	BASE_FRAME_INTERVAL = 0.01
	# Target bitrate in bits per second used for simple pacing.
	TARGET_BITRATE = 2_000_000

	clientInfo = {}
	
	def __init__(self, clientInfo):
		self.clientInfo = clientInfo
		# Running RTP sequence number (increment per packet).
		self.seqnum = 0
		# Current frame interval used for pacing (seconds).
		self.frame_interval = self.BASE_FRAME_INTERVAL
		
	def run(self):
		threading.Thread(target=self.recvRtspRequest).start()
	
	def recvRtspRequest(self):
		"""Receive RTSP request from the client."""
		connSocket = self.clientInfo['rtspSocket'][0]
		while True:            
			data = connSocket.recv(256)
			if data:
				print("Data received:\n" + data.decode("utf-8"), flush=True)
				self.processRtspRequest(data.decode("utf-8"))
	
	def processRtspRequest(self, data):
		"""Process RTSP request sent from the client."""
		# Get the request type
		request = data.split('\n')
		line1 = request[0].split(' ')
		requestType = line1[0]
		
		# Get the media file name
		filename = line1[1]
		
		# Get the RTSP sequence number 
		seq = request[1].split(' ')
		
		# Process SETUP request
		if requestType == self.SETUP:
			if self.state == self.INIT:
				# Update state
				print("processing SETUP\n", flush=True)
				
				try:
					self.clientInfo['videoStream'] = VideoStream(filename)
					self.state = self.READY
				except IOError:
					self.replyRtsp(self.FILE_NOT_FOUND_404, seq[1])
				
				# Generate a randomized RTSP session ID
				self.clientInfo['session'] = randint(100000, 999999)
				
				# Send RTSP reply
				self.replyRtsp(self.OK_200, seq[1])
				
				# Get the RTP/UDP port from the last line
				self.clientInfo['rtpPort'] = request[2].split(' ')[3]
		
		# Process PLAY request 		
		elif requestType == self.PLAY:
			if self.state == self.READY:
				print("processing PLAY\n", flush=True)
				self.state = self.PLAYING
				
				# Create a new socket for RTP/UDP
				self.clientInfo["rtpSocket"] = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
				
				self.replyRtsp(self.OK_200, seq[1])
				
				# Create a new thread and start sending RTP packets
				self.clientInfo['event'] = threading.Event()
				self.clientInfo['worker']= threading.Thread(target=self.sendRtp) 
				self.clientInfo['worker'].start()
		
		# Process PAUSE request
		elif requestType == self.PAUSE:
			if self.state == self.PLAYING:
				print("processing PAUSE\n", flush=True)
				self.state = self.READY
				
				self.clientInfo['event'].set()
			
				self.replyRtsp(self.OK_200, seq[1])
		
		# Process TEARDOWN request
		elif requestType == self.TEARDOWN:
			print("processing TEARDOWN\n", flush=True)

			self.clientInfo['event'].set()
			
			self.replyRtsp(self.OK_200, seq[1])
			
			# Close the RTP socket
			self.clientInfo['rtpSocket'].close()
			
	def sendRtp(self):
		"""Send RTP packets over UDP.

		Frames are fragmented into multiple RTP packets if they exceed
		the configured MAX_RTP_PAYLOAD size. All packets belonging to
		the same frame share the same RTP timestamp and the marker bit
		is set only on the last fragment.
		"""
		while True:
			# Wait according to the current frame interval; exit early on pause/teardown.
			if self.clientInfo['event'].wait(self.frame_interval):
				break

			data = self.clientInfo['videoStream'].nextFrame()
			if not data:
				continue

			frame_length_bytes = len(data)
			frame_bits = frame_length_bytes * 8

			# Simple sender-side rate control: adapt frame interval based on frame size.
			if frame_bits > 0:
				min_interval_from_bitrate = frame_bits / float(self.TARGET_BITRATE)
				self.frame_interval = max(self.BASE_FRAME_INTERVAL, min_interval_from_bitrate)

			try:
				address = self.clientInfo['rtspSocket'][1][0]
				port = int(self.clientInfo['rtpPort'])
				self._send_frame_fragments(data, address, port)
			except Exception as e:
				print(f"Error: {e}", flush=True)

	def _send_frame_fragments(self, frame_data, address, port):
		"""Fragment a single JPEG frame into RTP packets and send them."""
		version = 2
		padding = 0
		extension = 0
		cc = 0
		pt = 26  # MJPEG type
		ssrc = 0

		timestamp = int(time())
		total_length = len(frame_data)

		if total_length <= self.MAX_RTP_PAYLOAD:
			# Single-packet frame.
			self.seqnum += 1
			marker = 1
			packet = self._build_rtp_packet(
				version,
				padding,
				extension,
				cc,
				self.seqnum,
				marker,
				pt,
				ssrc,
				frame_data,
				timestamp,
			)
			self.clientInfo['rtpSocket'].sendto(packet, (address, port))
			print(f"Sent {total_length} bytes", flush=True)
			return

		# Multi-packet frame: fragment payload.
		offset = 0
		while offset < total_length:
			end = min(offset + self.MAX_RTP_PAYLOAD, total_length)
			fragment = frame_data[offset:end]
			offset = end

			self.seqnum += 1
			# Marker bit is set only on the last fragment of the frame.
			marker = 1 if offset >= total_length else 0

			packet = self._build_rtp_packet(
				version,
				padding,
				extension,
				cc,
				self.seqnum,
				marker,
				pt,
				ssrc,
				fragment,
				timestamp,
			)
			self.clientInfo['rtpSocket'].sendto(packet, (address, port))
			print(f"Sent a {len(frame_data)} bytes fragment", flush=True)

	def _build_rtp_packet(
		self,
		version, 
		padding, 
		extension, 
		cc, seqnum, 
		marker, 
		pt, 
		ssrc, 
		payload, 
		timestamp
	):
		"""Construct an RTP packet for a single fragment."""
		rtpPacket = RtpPacket()
		rtpPacket.encode(
			version, 
			padding, 
			extension, 
			cc, 
			seqnum, 
			marker, 
			pt, 
			ssrc, 
			payload, 
			timestamp=timestamp
		)
		return rtpPacket.getPacket()
		
	def replyRtsp(self, code, seq):
		"""Send RTSP reply to the client."""
		if code == self.OK_200:
			#print("200 OK")
			reply = 'RTSP/1.0 200 OK\nCSeq: ' + seq + '\nSession: ' + str(self.clientInfo['session'])
			connSocket = self.clientInfo['rtspSocket'][0]
			connSocket.send(reply.encode())
		
		# Error messages
		elif code == self.FILE_NOT_FOUND_404:
			print("404 NOT FOUND")
		elif code == self.CON_ERR_500:
			print("500 CONNECTION ERROR")
