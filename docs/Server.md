# Server.py Documentation

## Overview
The `Server.py` module implements the main RTSP (Real-Time Streaming Protocol) server that listens for incoming client connections and spawns worker threads to handle each client session.

## Libraries
- **sys**: Command-line argument handling
- **socket**: Network communication
- **ServerWorker**: Worker class that handles individual client sessions

## Class: Server

Main server class that manages incoming RTSP connections.

### Methods

#### `main(self)`
**Purpose**: Main server loop that listens for and accepts client connections.

**Functionality**:

1. **Argument Parsing**:
   - Reads server port from command-line arguments
   - Displays usage message if arguments are missing
   - Format: `python Server.py Server_port`

2. **Socket Creation**:
   - Creates TCP socket for RTSP signaling
   - Binds to all network interfaces (`''`) on specified port
   - Sets socket to listen mode with backlog of 5 connections

3. **Connection Acceptance Loop**:
   - Runs indefinitely, accepting client connections
   - For each connection:
     - Creates a `clientInfo` dictionary
     - Stores the accepted socket and client address
     - Spawns a `ServerWorker` thread to handle the client
     - Logs connection details (IP address and port)

**Error Handling**:
- Catches exceptions during argument parsing
- Displays usage instructions if port is not provided

---

## Server Architecture

### Multi-Client Support
The server uses a multi-threaded architecture:
- **Main Thread**: Accepts incoming connections
- **Worker Threads**: Each client gets its own `ServerWorker` thread

### Connection Flow

```
Client 1 ──┐
           ├──> Server (Main Thread) ──┬──> ServerWorker 1
Client 2 ──┘                           ├──> ServerWorker 2
                                       └──> ServerWorker N
```


## Protocol Details

### RTSP over TCP
- Server uses TCP for reliable RTSP signaling
- Each client connection is handled separately
- RTSP messages are text-based (similar to HTTP)

### Port Configuration
- **RTSP Port**: Specified via command-line (e.g., 8554)
- **RTP Port**: Specified by client in SETUP request
- **RTCP Port**: = RTP port + 1

## Integration

### Works With
- **ServerWorker.py**: Handles individual client sessions
- **Client.py**: Connects to this server for video streaming
- **VideoStream.py**: Provides video data to workers

### Workflow
1. Server starts and listens on specified port
2. Client connects via RTSP
3. Server accepts connection and creates worker
4. Worker handles RTSP requests (SETUP, PLAY, PAUSE, TEARDOWN)
5. Worker streams video via RTP
6. Worker receives RTCP feedback
7. Connection closes on TEARDOWN

## Configuration

### Listen Backlog
- Set to 5 concurrent pending connections
- Can be adjusted based on expected load

### Binding Address
- Currently binds to `' '` (all interfaces)
- Can be changed to specific IP for security

## Notes

- Server runs indefinitely (use Ctrl+C to stop)
- Each client gets a separate thread
- Each client connection is independent
