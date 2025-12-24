# Project: Socket Programming – Video Streaming with RTSP and RTP

Welcome to the video streaming lab where you'll build a client and server for streaming MJPEG video using **RTSP** (control, TCP) and **RTP** (media, UDP). Your core tasks will be:

- **Implementing the RTSP protocol on the client** (handling all required commands)
- **Implementing RTP packetization in the server** (building compliant RTP packets for each video frame)

---

## Protocol Overview

- **Control Channel (RTSP over TCP):**
  - Used for SETUP, PLAY, PAUSE, TEARDOWN, etc.
  - Default RTSP port: `554` (for this lab, use >1024)
  - Reliable, ordered delivery of control messages

- **Media Stream (RTP over UDP):**
  - Streams raw media as packets for low latency
  - Default: UDP transport (can lose packets, but is fast)

---

## Codebase Components

- **Client/ClientLauncher**:  
  - `ClientLauncher.py` creates the client and UI.  
  - Implement button handlers in `Client.py`.  
  - **Do not modify `ClientLauncher.py`.**

- **Server/ServerWorker**:  
  - Handles incoming RTSP from the client and streams video via RTP.
  - RTSP interaction is implemented for you.
  - **Do not modify these modules for logic, only handle RTP packetization.**

- **RtpPacket**:  
  - Processes RTP packets (encode/decode).
  - **You MUST implement the `encode` method** (see later).

- **VideoStream**:  
  - Reads video frames from MJPEG file on disk.
  - **Do not modify this class.**

---

## How to Run

1. **Start the Server:**
   ```bash
   python Server.py <server_port>
   ```
   - Use any unused port number higher than 1024 (not 554).

2. **Start the Client:**
   ```bash
   python ClientLauncher.py <server_host> <server_port> <rtp_port> <video_file>
   ```
   - `<server_host>` – address of your server.
   - `<server_port>` – port from above.
   - `<rtp_port>` – local UDP port to receive RTP.
   - `<video_file>` – e.g., `movie.Mjpeg`.

A window will pop up for RTSP controls:

![Sample Client Window](../imgs/window.png)

---

## RTSP Command Flow

- Click UI buttons to send RTSP commands:
    1. **SETUP** – Prepares streaming session and transport.
    2. **PLAY** – Starts/restarts playback.
    3. **PAUSE** – Pauses playback.
    4. **TEARDOWN** – Ends session and closes sockets.

**Server responds to every request**:

- `200 OK` – Success
- `404` – File not found
- `500` – Connection error  
  _(Only implement these response codes.)_

For further protocol details, consult [RFC 2326](https://datatracker.ietf.org/doc/html/rfc2326).

---

## Client Implementation Tips

Implement the RTSP commands (as called by button handlers):

### RTSP Request Types & Required Headers

| Command  | Required Headers                                         |
|----------|----------------------------------------------------------|
| SETUP    | `CSeq`, `Transport` (specify client RTP port)           |
| PLAY     | `CSeq`, `Session` (use ID from SETUP reply)             |
| PAUSE    | `CSeq`, `Session`                                       |
| TEARDOWN | `CSeq`, `Session`                                       |

- Increment `CSeq` by 1 for each new request (starts at 1).
- Always send RTSP on the persistent TCP connection.
- Parse `Session` from SETUP response and reuse it.

#### Example RTSP Conversation

```
C: SETUP movie.Mjpeg RTSP/1.0
C: CSeq: 1
C: Transport: RTP/UDP; client_port=25000

S: RTSP/1.0 200 OK
S: CSeq: 1
S: Session: 123456

C: PLAY movie.Mjpeg RTSP/1.0
C: CSeq: 2
C: Session: 123456

S: RTSP/1.0 200 OK
S: CSeq: 2
S: Session: 123456

C: PAUSE movie.Mjpeg RTSP/1.0
C: CSeq: 3
C: Session: 123456

S: RTSP/1.0 200 OK
S: CSeq: 3
S: Session: 123456

C: TEARDOWN movie.Mjpeg RTSP/1.0
C: CSeq: 4
C: Session: 123456

S: RTSP/1.0 200 OK
S: CSeq: 4
S: Session: 123456
```

#### State Machine
Maintain client state: e.g., `INIT` → `READY` → `PLAYING` → `READY` for pause, etc.

![State Machine](../imgs/client_state.png)
---

## Server-Side: RTP Packetization

When the client sends **PLAY**, the server reads one video frame at a time and constructs a compliant RTP packet:

- Every 50ms, one frame sent as an RTP packet.
- Use the `RtpPacket.encode()` method to fill in the packet:

### RTP Packet Construction Checklist

- **Version (V):** 2
- **Padding (P):** 0
- **Extension (X):** 0
- **CSRC Count (CC):** 0
- **Marker (M):** 0
- **Payload Type (PT):** 26 (MJPEG)
- **Sequence Number:** frame number (from server)
- **Timestamp:** use Python’s `time` module
- **SSRC:** any int (unique server identifier, constant is fine)
- **No CSRC field** (not used)

Packet header = **12 bytes**.

**Diagram:**

![RTP Packet Structure](../imgs/RTP_packet.png)

- Fill in all RTP packet header fields in the `header` bytearray.
- Copy the frame data into the RTP packet payload.

*Network byte order is big-endian; Python uses this by default, so direct assignment is okay.*

---

### Bit Manipulation: Examples

To set bits in header bytes (bit 0 is highest, bit 7 is lowest):

```python
# Set bit n in byte: (byte is a number)
mybyte = mybyte | (1 << (7 - n))

# Set bits n and n+1 to value foo (need 2 bits)
mybyte = mybyte | (foo << (7 - n))

# Copy 16-bit integer foo into 2 bytes:
b1 = (foo >> 8) & 0xFF
b2 = foo & 0xFF
```

To copy a 32-bit integer, use 4 bytes in similar fashion.

#### Example RTP Header Byte

To fill the first header byte with `V=2, P=0, X=0, CC=3`:

| Bits     | 1 0 | 0 | 0 | 0 0 1 1 |
|----------|-----|---|---|---------|
| Meaning  | V=2 | P | X | CC=3    |

---

## Advanced features

- **HD Video Streaming:**  
  - Support 720p/1080p (fragment frames >MTU).
  - Implement efficient packetization, adaptive retransmission, smooth playback.
  - Analyze frame loss and network usage.

- **Client-Side Caching:**  
  - Pre-buffer N frames after SETUP, to start PLAY from buffer (reduces jitter). Pre-buffer N frames ahead of the client.

---

## Appendix

### 1. Proprietary MJPEG Format

- Video file is a sequence of JPEG frames, each preceded by a 5-byte header stating the image size.
- Server extracts each frame and sends as a single RTP packet to the client at fixed intervals (e.g., 50ms).
- The client decodes and displays each received JPEG frame.

Example test file: **movie.Mjpeg**

### 2. HD and Caching Test Files

- JPEG image markers: Start = `\xff\xd8`, End = `\xff\xd9`
- Example MJPEG sample sources:
    - [filesamples.com (MJPEG)](https://filesamples.com/formats/mjpeg)
    - [sample-files-online.com (MJPEG)](https://sample-files-online.com/samples/mjpeg)

---

## Grading Rubric (Total 10 Points)

| No. | Requirement                                                                 | Points |
|-----|------------------------------------------------------------------------------|--------|
| 1   | RTSP client protocol & RTP server packetization                              | 4      |
| 2   | HD Video Streaming                                                           | 3      |
| 3   | Client-Side Caching                                                          | 2.5    |
| 4   | Report                                                                       | 0.5    |

---

## Group Requirement & Submission Guidelines

- Work in groups of **3 students**.
- Only **one group member submits**.
- Submission: ZIP all files and upload as `MSSV1_MSSV2_MSSV3.zip` (use your student numbers).

---

