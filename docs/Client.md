# Client.py Documentation

## Overview
The `Client.py` module implements an RTP (Real-time Transport Protocol) client with a GUI interface for streaming video over a network. It handles RTSP (Real-Time Streaming Protocol) signaling, RTP packet reception, RTCP (RTP Control Protocol) feedback, and video playback.

## Dependencies
- **tkinter**: GUI framework for the client interface
- **PIL (Pillow)**: Image processing for displaying video frames
- **socket**: Network communication
- **threading**: Multi-threaded operation for concurrent tasks
- **queue**: Frame buffering for smooth playback

## Modules
- **RtpPacket**: Custom module for RTP packet handling
- **RtcpPacket**: Custom module for RTCP packet handling

## Class: Client

The main class that implements the RTP video streaming client.

### Constants

#### Client States
- `INIT = 0`: Initial state before setup
- `READY = 1`: Ready to play after successful setup
- `PLAYING = 2`: Currently playing video

#### RTSP Request Types
- `SETUP = 0`: Setup request to initialize session
- `PLAY = 1`: Play request to start streaming
- `PAUSE = 2`: Pause request to stop streaming temporarily
- `TEARDOWN = 3`: Teardown request to end session

#### Playback Configuration
- `FPS = 20`: Target frames per second for playback
- `N = 100`: Queue size for frame buffering
- `QUEUE_REFILL_THRESHOLD = 90`: Threshold to request more frames from server

### Methods

#### `__init__(self, master, serveraddr, serverport, rtpport, filename)`
**Purpose**: Initialize the RTP client with connection parameters and GUI.

**Parameters**:
- `master`: Tkinter root window
- `serveraddr`: Server IP address or hostname
- `serverport`: RTSP server port
- `rtpport`: RTP port for receiving video packets
- `filename`: Name of the video file to stream

**Functionality**:
- Initializes client state and connection parameters
- Sets up RTSP session variables
- Initializes statistics tracking (packets received, lost, jitter, etc.)
- Creates the GUI interface
- Initializes threading events and queues

---

#### `createWidgets(self)`
**Purpose**: Build the graphical user interface.

**Components Created**:
- Video display label
- Control buttons (Setup, Play, Pause, Teardown)
- Statistics display area

---

#### `setupMovie(self)`
**Purpose**: Handle the Setup button click event.

**Functionality**:
- Sends SETUP RTSP request to server
- Initializes RTP socket for receiving video
- Transitions client to READY state

---

#### `exitClient(self)`
**Purpose**: Handle the Teardown button click event.

**Functionality**:
- Sends TEARDOWN RTSP request
- Closes all sockets and threads
- Cleans up resources
- Exits the application

---

#### `pauseMovie(self)`
**Purpose**: Handle the Pause button click event.

**Functionality**:
- Sends PAUSE RTSP request
- Stops video playback
- Transitions to READY state

---

#### `playMovie(self)`
**Purpose**: Handle the Play button click event.

**Functionality**:
- Sends PLAY RTSP request
- Starts RTP listener thread if not already running
- Starts UI consumer thread for frame display
- Starts queue monitor thread
- Transitions to PLAYING state

---

#### `listenRtp(self)`
**Purpose**: Listen for incoming RTP packets on a separate thread.

**Functionality**:
- Continuously receives RTP packets from the server
- Decodes packet headers and extracts payload
- Updates statistics (packets received, lost, jitter)
- Adds frames to the playback queue
- Handles packet loss detection and sequence number tracking

**Statistics Tracked**:
- Total packets received
- Packets lost
- Interarrival jitter
- Sequence numbers
- Timestamps

---

#### `uiConsumer(self)`
**Purpose**: UI consumer thread that displays frames from the queue.

**Functionality**:
- Runs on a separate thread to maintain smooth playback
- Retrieves frames from the queue at the target FPS
- Updates the GUI with new frames
- Handles timing to maintain consistent frame rate

---

#### `monitorQueue(self)`
**Purpose**: Monitor queue size and manage PLAY/PAUSE requests to the server.

**Functionality**:
- Checks queue size periodically
- Sends PAUSE when queue is full (prevents overflow)
- Sends PLAY when queue needs refilling
- Implements adaptive flow control

---

#### `updateMovie(self, frameData)`
**Purpose**: Update the image file as a video frame in the GUI.

**Parameters**:
- `frameData`: JPEG image data as bytes

**Functionality**:
- Converts JPEG bytes to displayable image
- Updates the GUI label with the new frame

---

#### `connectToServer(self)`
**Purpose**: Connect to the server and start a new RTSP/TCP session.

**Functionality**:
- Creates TCP socket for RTSP signaling
- Connects to the specified server address and port

---

#### `sendRtspRequest(self, requestCode)`
**Purpose**: Send RTSP request to the server.

**Parameters**:
- `requestCode`: Type of request (SETUP, PLAY, PAUSE, TEARDOWN)

**Functionality**:
- Formats RTSP request message
- Includes session ID and sequence number
- Sends request over TCP socket
- Waits for and processes server reply

---

#### `recvRtspReply(self)`
**Purpose**: Receive RTSP reply from the server.

**Returns**: Raw reply data from server

**Functionality**:
- Receives data from RTSP socket
- Returns the reply for parsing

---

#### `parseRtspReply(self, data)`
**Purpose**: Parse the RTSP reply from the server.

**Parameters**:
- `data`: Raw RTSP reply data

**Functionality**:
- Extracts status code, session ID, and other parameters
- Handles different response types
- Updates client state based on response
- Displays error messages if needed

---

#### `openRtpPort(self)`
**Purpose**: Open RTP socket bound to a specified port.

**Functionality**:
- Creates UDP socket for RTP packets
- Binds to the specified RTP port
- Sets socket timeout for non-blocking operation
- Starts RTCP reporting thread

---

#### `sendRtcpReports(self)`
**Purpose**: Periodically send RTCP Receiver Reports to the server.

**Functionality**:
- Runs on a separate thread
- Sends reports every 5 seconds
- Includes statistics: fraction lost, cumulative lost, jitter, etc.
- Provides feedback to server for quality monitoring

**RTCP Report Fields**:
- SSRC (Synchronization Source)
- Fraction lost
- Cumulative packets lost
- Extended highest sequence number
- Interarrival jitter
- Last SR timestamp
- Delay since last SR

---

#### `calculateFractionLost(self)`
**Purpose**: Calculate 8-bit fraction of packets lost since last report.

**Returns**: Fraction lost as integer (0-255)

**Algorithm**:
- Compares expected vs. received packets
- Returns value scaled to 0-255 range
- 0 = no loss, 255 = 100% loss

---

#### `calculateExtendedSeq(self)`
**Purpose**: Calculate extended highest sequence number received.

**Returns**: 32-bit extended sequence number

**Functionality**:
- Handles sequence number wraparound
- Maintains cycle count for extended numbering

---

#### `calculateDLSR(self)`
**Purpose**: Calculate Delay Since Last SR (DLSR) in 1/65536 seconds.

**Returns**: DLSR value for RTCP report

**Functionality**:
- Calculates time since last Sender Report
- Converts to RTCP time units (1/65536 seconds)

---

#### `handler(self)`
**Purpose**: Handler for explicitly closing the GUI window.

**Functionality**:
- Called when user closes the window
- Performs cleanup
- Sends TEARDOWN if session is active

---

## Key Features

### Multi-threaded Architecture
The client uses multiple threads for concurrent operations:
1. **Main Thread**: GUI event loop
2. **RTP Listener Thread**: Receives and processes RTP packets
3. **UI Consumer Thread**: Displays frames at consistent frame rate
4. **Queue Monitor Thread**: Manages flow control
5. **RTCP Reporter Thread**: Sends periodic feedback to server

### Frame Buffering
- Uses a queue to buffer frames for smooth playback
- Prevents frame drops due to network jitter
- Implements adaptive flow control

### Statistics Tracking
Comprehensive statistics for monitoring stream quality:
- Packet loss rate
- Jitter
- Sequence number tracking
- Timestamp analysis

### RTCP Feedback
Provides real-time feedback to the server about:
- Reception quality
- Packet loss
- Network conditions

## Protocol Flow

1. **Setup Phase**:
   - Client sends SETUP request
   - Server responds with session ID
   - Client opens RTP socket
   - Client pre-buffer N frames

2. **Playing Phase**:
   - **UI Consumer Thread**: Retrieves frames from queue and displays at target FPS (20)
   - **Queue Monitor Thread**: Monitors queue size continuously
     - When queue is nearly full (≥N): Sends PAUSE to server to stop incoming packets
     - When queue drops below threshold (<90): Sends PLAY to server to refill
   - **RTCP Reporter Thread**: Sends periodic receiver reports to server

3. **Pause Phase**:
   -  UI consumer stops displaying buffered frames but Queue continues filling.
   - Client maintains session

4. **Teardown Phase**:
   - Client sends TEARDOWN request
   - Server closes session
   - All threads terminate
   - Client cleans up resources
