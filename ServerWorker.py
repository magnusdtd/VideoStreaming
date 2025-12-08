from random import randint
import sys, traceback, threading, socket
from time import time

from VideoStream import VideoStream
from RtpPacket import RtpPacket
from RtcpPacket import RtcpPacket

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

	MAX_RTP_PAYLOAD = 1200
	INIT_FRAME_INTERVAL = 0.01  # Initial frame interval (100 FPS)
	MIN_FRAME_INTERVAL = 0.01  # Minimum interval (100 FPS max)
	MAX_FRAME_INTERVAL = 0.1  # Maximum interval (10 FPS min)
	
	# Adaptive control parameters
	LOSS_THRESHOLD_LOW = 1  # 1% packet loss - good network
	LOSS_THRESHOLD_MEDIUM = 5  # 5% packet loss - moderate congestion
	LOSS_THRESHOLD_HIGH = 10  # 10% packet loss - high congestion

	clientInfo = {}
	
	def __init__(self, clientInfo):
		self.clientInfo = clientInfo
		self.seqnum = 0 # Running RTP sequence number (increment per packet).
		self.currentFrameInterval = self.INIT_FRAME_INTERVAL
		self.rtcpSocket = None
		self.rtcpThread = None
		self.lastPacketLossRate = 0.0
		
	def run(self):
		threading.Thread(target=self.recvRtspRequest).start()
		# RTCP receiver will be started when RTP socket is created
	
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
				
				# Create RTCP socket to receive Receiver Reports
				# RTCP port is server RTSP port + 1
				try:
					# Get server port from RTSP socket
					serverPort = self.clientInfo['rtspSocket'][0].getsockname()[1]
					rtcpPort = serverPort + 1
					self.rtcpSocket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
					self.rtcpSocket.bind(('', rtcpPort))
					self.rtcpSocket.settimeout(1.0)
					print(f"[ServerWorker] RTCP socket bound to port {rtcpPort}", flush=True)
					
					# Start RTCP receiver thread
					self.rtcpThread = threading.Thread(target=self.recvRtcpReports)
					self.rtcpThread.daemon = True
					self.rtcpThread.start()
				except Exception as e:
					print(f"[ServerWorker] Warning: Could not set up RTCP socket: {e}", flush=True)
					self.rtcpSocket = None
				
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
			
			# Close RTCP socket if it exists
			if self.rtcpSocket:
				try:
					self.rtcpSocket.close()
				except:
					pass
				finally:
					self.rtcpSocket = None
			
	def sendRtp(self):
		"""Send RTP packets over UDP.

		Frames are fragmented into multiple RTP packets if they exceed
		the configured MAX_RTP_PAYLOAD size. All packets belonging to
		the same frame share the same RTP timestamp and the marker bit
		is set only on the last fragment.
		"""
		while True:
			# Wait according to the current frame interval (adaptive); exit early on pause/teardown.
			if self.clientInfo['event'].wait(self.currentFrameInterval):
				break

			data = self.clientInfo['videoStream'].nextFrame()
			if not data:
				continue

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
	
	def recvRtcpReports(self):
		"""Receive and process RTCP Receiver Reports from the client."""
		if not self.rtcpSocket:
			return
		
		while self.state == self.PLAYING:
			# Check if socket is still valid before attempting to receive
			if not self.rtcpSocket:
				break
			try:
				data, addr = self.rtcpSocket.recvfrom(1024)
				if data:
					rtcpPacket = RtcpPacket()
					rtcpPacket.decode(data)
					
					if rtcpPacket.packet_type() == RtcpPacket.RTCP_RR:
						# Extract statistics from Receiver Report
						fraction_lost = rtcpPacket.fraction_lost()
						cumulative_lost = rtcpPacket.cumulative_lost()
						
						# Convert fraction lost (0-255) to percentage
						packet_loss_rate = (fraction_lost / 256.0) * 100.0
						self.lastPacketLossRate = packet_loss_rate
						
						print(f"[RTCP] Received Receiver Report from {addr}: "
						      f"Loss Rate={packet_loss_rate:.2f}%, "
						      f"Cumulative Lost={cumulative_lost}", flush=True)
						
						# Adaptive congestion control based on packet loss
						self.adjustFrameInterval(packet_loss_rate)
					
			except socket.timeout:
				# Timeout is normal, continue listening
				continue
			except Exception as e:
				if self.state != self.PLAYING or not self.rtcpSocket:
					break
				print(f"[RTCP] Error receiving report: {e}", flush=True)
	
	def adjustFrameInterval(self, packet_loss_rate):
		"""
		Adjust frame interval based on packet loss rate.
		
		Adaptive strategy:
		- Low loss (< 1%): Use minimum interval (high FPS)
		- Medium loss (1-5%): Gradually increase interval
		- High loss (5-10%): Significantly increase interval
		- Very high loss (> 10%): Use maximum interval (low FPS)
		"""
		old_interval = self.currentFrameInterval
		
		if packet_loss_rate < self.LOSS_THRESHOLD_LOW:
			# Good network - use minimum interval (high FPS)
			self.currentFrameInterval = self.MIN_FRAME_INTERVAL
		elif packet_loss_rate < self.LOSS_THRESHOLD_MEDIUM:
			# Moderate congestion - increase interval slightly
			# Linear interpolation between MIN and 2*MIN
			ratio = (packet_loss_rate - self.LOSS_THRESHOLD_LOW) / (self.LOSS_THRESHOLD_MEDIUM - self.LOSS_THRESHOLD_LOW)
			self.currentFrameInterval = self.MIN_FRAME_INTERVAL * (1 + ratio)
		elif packet_loss_rate < self.LOSS_THRESHOLD_HIGH:
			# High congestion - increase interval more
			# Linear interpolation between 2*MIN and 5*MIN
			ratio = (packet_loss_rate - self.LOSS_THRESHOLD_MEDIUM) / (self.LOSS_THRESHOLD_HIGH - self.LOSS_THRESHOLD_MEDIUM)
			self.currentFrameInterval = self.MIN_FRAME_INTERVAL * (2 + 3 * ratio)
		else:
			# Very high congestion - use maximum interval (low FPS)
			self.currentFrameInterval = self.MAX_FRAME_INTERVAL
		
		# Clamp to valid range
		self.currentFrameInterval = max(self.MIN_FRAME_INTERVAL, 
		                                min(self.MAX_FRAME_INTERVAL, self.currentFrameInterval))
		
		if abs(old_interval - self.currentFrameInterval) > 0.001:
			fps = 1.0 / self.currentFrameInterval
			print(f"[Adaptive Control] Adjusted frame interval: {old_interval:.3f}s -> "
			      f"{self.currentFrameInterval:.3f}s ({fps:.1f} FPS) due to {packet_loss_rate:.2f}% loss", flush=True)
