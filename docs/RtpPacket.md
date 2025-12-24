# RtpPacket.py Documentation

## Overview
The `RtpPacket.py` module implements RTP (Real-time Transport Protocol) packet encoding and decoding. RTP is used for delivering video over IP networks, providing sequence numbering, timestamping, and payload type identification.

## Libraries
- **sys**: System-specific parameters
- **time**: Timestamp generation

## Constants
- `HEADER_SIZE = 12`: Size of the RTP header in bytes

## Class: RtpPacket

Handles creation, encoding, and decoding of RTP packets for video streaming.

### Class Variables
- `header`: bytearray of size 12 bytes to store RTP header

### Methods

#### `__init__(self)`
**Purpose**: Initialize an empty RTP packet.

---

#### `encode(self, version, padding, extension, cc, seqnum, marker, pt, ssrc, payload, timestamp=None)`
**Purpose**: Encode an RTP packet with header fields and payload data.

**Parameters**:
- `version` (int): RTP version (typically 2)
- `padding` (int): Padding bit (0 or 1)
- `extension` (int): Extension bit (0 or 1)
- `cc` (int): CSRC count (0-15)
- `seqnum` (int): Sequence number (0-65535)
- `marker` (int): Marker bit (0 or 1)
- `pt` (int): Payload type (0-127)
- `ssrc` (int): Synchronization source identifier
- `payload` (bytes): Actual payload data (video frame fragment)
- `timestamp` (int, optional): RTP timestamp; if None, uses current Unix time

**RTP Header Structure (12 bytes)**:

```
 0                   1                   2                   3
 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|V=2|P|X|  CC   |M|     PT      |       Sequence Number         |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                           Timestamp                           |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                             SSRC                              |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
```

**Field Descriptions**:
- **Byte 0**: Version (2 bits) + Padding (1 bit) + Extension (1 bit) + CC (4 bits)
- **Byte 1**: Marker (1 bit) + Payload Type (7 bits)
- **Bytes 2-3**: Sequence Number (16 bits)
- **Bytes 4-7**: Timestamp (32 bits)
- **Bytes 8-11**: SSRC (32 bits)

**Functionality**:
- Creates a 12-byte header bytearray
- Packs all header fields according to RTP specification
- Uses current time as timestamp if not provided
- Stores payload separately
- Uses big-endian (network) byte order

---

#### `decode(self, byteStream)`
**Purpose**: Decode an RTP packet from a byte stream.

**Parameters**:
- `byteStream` (bytes): Complete RTP packet received from network

**Functionality**:
- Extracts first 12 bytes as header
- Stores remaining bytes as payload
- Allows subsequent field extraction using getter methods

---

#### `version(self)`
**Purpose**: Extract RTP version from the header.

**Returns**: Integer (typically 2)

**Functionality**:
- Reads top 2 bits of byte 0
- Shifts right by 6 positions

---

#### `seqNum(self)`
**Purpose**: Extract sequence number from the header.

**Returns**: Integer (0-65535)

**Functionality**:
- Reads bytes 2-3
- Combines into 16-bit integer
- Used for detecting packet loss and reordering

---

#### `timestamp(self)`
**Purpose**: Extract timestamp from the header.

**Returns**: 32-bit integer timestamp

**Functionality**:
- Reads bytes 4-7
- Combines into 32-bit integer
- Used for synchronization and jitter calculation

---

#### `payloadType(self)`
**Purpose**: Extract payload type from the header.

**Returns**: Integer (0-127)

**Functionality**:
- Reads byte 1
- Masks with 127 (0x7F) to get lower 7 bits
- Identifies the format of the payload (e.g., JPEG = 26)

---

#### `marker(self)`
**Purpose**: Extract marker bit from the header.

**Returns**: Integer (0 or 1)

**Functionality**:
- Reads byte 1
- Shifts right by 7 to get the marker bit
- Indicates end of frame or significant event

---

#### `getPayload(self)`
**Purpose**: Return the payload data.

**Returns**: bytes object containing the payload

**Functionality**:
- Returns the stored payload (video frame fragment)

---

#### `getPacket(self)`
**Purpose**: Return the complete RTP packet.

**Returns**: bytes object (header + payload)

**Functionality**:
- Concatenates header and payload
- Used when sending packet over network

---

## RTP Header Field Details

### Version (V)
- **Size**: 2 bits
- **Value**: 2 (current RTP version)
- **Purpose**: Identifies RTP version

### Padding (P)
- **Size**: 1 bit
- **Value**: 0 or 1
- **Purpose**: Indicates if packet has padding bytes at the end

### Extension (X)
- **Size**: 1 bit
- **Value**: 0 or 1
- **Purpose**: Indicates if header has extensions

### CSRC Count (CC)
- **Size**: 4 bits
- **Value**: 0-15
- **Purpose**: Number of CSRC identifiers following the header

### Marker (M)
- **Size**: 1 bit
- **Value**: 0 or 1
- **Purpose**: Application-specific; often marks end of frame

### Payload Type (PT)
- **Size**: 7 bits
- **Value**: 0-127
- **Purpose**: Identifies payload format
- **Common Values**:
  - 26 = JPEG
  - 31 = H.261
  - 34 = H.263

### Sequence Number
- **Size**: 16 bits
- **Value**: 0-65535
- **Purpose**: Increments by 1 for each packet; used to detect loss and reorder packets

### Timestamp
- **Size**: 32 bits
- **Purpose**: Sampling instant of first byte in payload; used for synchronization

### SSRC (Synchronization Source)
- **Size**: 32 bits
- **Purpose**: Uniquely identifies the source of the RTP stream

## Usage Examples

### Encoding an RTP Packet
```python
from RtpPacket import RtpPacket

# Create packet
rtp = RtpPacket()

# Encode with video frame data
rtp.encode(
    version=2,           # RTP version 2
    padding=0,           # No padding
    extension=0,         # No extension
    cc=0,                # No CSRC
    seqnum=100,          # Sequence number
    marker=1,            # End of frame
    pt=26,               # JPEG payload
    ssrc=12345,          # Source ID
    payload=frame_data,  # JPEG bytes
    timestamp=1234567890 # Optional timestamp
)

# Get complete packet
packet = rtp.getPacket()

# Send over UDP
sock.sendto(packet, client_address)
```

### Decoding an RTP Packet
```python
from RtpPacket import RtpPacket

# Receive packet
data, addr = sock.recvfrom(2048)

# Decode
rtp = RtpPacket()
rtp.decode(data)

# Extract fields
version = rtp.version()
seq = rtp.seqNum()
timestamp = rtp.timestamp()
marker = rtp.marker()
payload_type = rtp.payloadType()
payload = rtp.getPayload()

# Check if end of frame
if marker == 1:
    print("End of frame marker set")

# Process payload
process_video_frame(payload)
```

### Frame Fragmentation Example
```python
# Multiple packets for same frame share timestamp
frame_timestamp = int(time())

for i, fragment in enumerate(fragments):
    rtp = RtpPacket()
    rtp.encode(
        version=2,
        padding=0,
        extension=0,
        cc=0,
        seqnum=base_seq + i,
        marker=1 if i == len(fragments)-1 else 0,  # Mark last fragment
        pt=26,
        ssrc=12345,
        payload=fragment,
        timestamp=frame_timestamp  # Same for all fragments
    )
    sock.sendto(rtp.getPacket(), client_address)
```

## Integration

This module is used by:
- **Client.py**: Decodes received RTP packets to extract video frames
- **ServerWorker.py**: Encodes video frames into RTP packets for transmission

## Key Concepts

### Sequence Numbers
- Increment by 1 for each packet
- Wrap around at 65535
- Used to detect:
  - Packet loss (gaps in sequence)
  - Packet reordering
  - Duplicate packets

### Timestamps
- All packets of the same frame share the same timestamp
- Used for:
  - Synchronization
  - Jitter calculation
  - Playback timing

### Marker Bit
- Application-defined significance
- Common uses:
  - Mark end of video frame (this project uses it to mark end of frame)
  - Mark end of audio talk spurt
  - Indicate important events

### Fragmentation
- Large frames split into multiple RTP packets
- All fragments share same timestamp
- Only last fragment has marker bit set
- Sequential sequence numbers

## Notes

- All multi-byte fields use big-endian (network) byte order
- Maximum payload size determined by MTU (typically ~1200-1400 bytes)
- Sequence numbers wrap around (modulo 65536)
- Timestamps can wrap around (modulo 2^32)
