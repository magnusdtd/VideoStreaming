import sys, socket

from ServerWorker import ServerWorker

class Server:	
	
	def main(self):
		try:
			SERVER_PORT = int(sys.argv[1])
		except:
			print("[Usage: Server.py Server_port]\n")
			return

		print(f"[Server] Starting RTSP server on port {SERVER_PORT}...")

		rtspSocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
		rtspSocket.bind(('', SERVER_PORT))
		rtspSocket.listen(5)        

		print("[Server] Listening for incoming RTSP connections.")

		# Receive client info (address,port) through RTSP/TCP session
		while True:
			clientInfo = {}
			clientInfo['rtspSocket'] = rtspSocket.accept()
			addr = clientInfo['rtspSocket'][1]
			print(f"[Server] Accepted RTSP connection from {addr[0]}:{addr[1]}")
			ServerWorker(clientInfo).run()		

if __name__ == "__main__":
	(Server()).main()


