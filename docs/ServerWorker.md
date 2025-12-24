# ServerWorker.py Documentation

## Overview
The `ServerWorker.py` module implements the worker thread that handles individual client RTSP sessions. It processes RTSP requests, streams video via RTP, receives RTCP feedback, and implements adaptive streaming based on network conditions.

## Libraries
- **random**: Generate random SSRC values
- **sys, traceback**: Error tracking
- **threading**: Multi-threaded operation
- **socket**: Network communication
- **time**: Timing and timestamps

## Modules
- **VideoStream**: Video file reading
- **RtpPacket**: RTP packet encoding
- **RtcpPacket**: RTCP packet decoding

## Class: ServerWorker

### Constants

#### RTSP Request Types
- `SETUP`, `PLAY`, `PAUSE`, `TEARDOWN`

#### Server States
- `INIT = 0`, `READY = 1`, `PLAYING = 2`

#### Response Codes
- `OK_200 = 0`, `FILE_NOT_FOUND_404 = 1`, `CON_ERR_500 = 2`

#### Configuration
- `MAX_RTP_PAYLOAD = 1200`: Maximum payload size per RTP packet

### Methods

#### `__init__(self, clientInfo)`
Initialize server worker for a client session.

#### `run(self)`
Main worker thread execution loop.

#### `recvRtspRequest(self)`
Receive RTSP request from client.

#### `processRtspRequest(self, data)`
Process RTSP request and send response. Handles SETUP, PLAY, PAUSE, TEARDOWN.

#### `sendRtp(self)`
Send RTP packets over UDP in separate thread.

#### `_send_frame_fragments(self, frame_data, address, port)`
Fragment JPEG frame into RTP packets and send.

#### `_build_rtp_packet(self, ...)`
Construct RTP packet for a fragment.

#### `replyRtsp(self, code, seq)`
Send RTSP reply to client.

#### `recvRtcpReports(self)`
Receive and process RTCP Receiver Reports.

#### `adjustFrameInterval(self, packet_loss_rate)`
Adjust frame interval based on packet loss rate for adaptive streaming.

