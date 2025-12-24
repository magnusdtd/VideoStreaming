# RtcpPacket.py Documentation

## Overview
The `RtcpPacket.py` module implements RTCP (Real-time Control Protocol) packet handling, specifically Receiver Report (RR) packets. RTCP provides feedback about the quality of RTP streams, enabling adaptive streaming and quality monitoring.

## Purpose
RTCP packets are used to:
- Report reception statistics to the sender
- Monitor packet loss and network conditions
- Calculate jitter and delay metrics
- Enable adaptive bitrate streaming

## Class: RtcpPacket

Handles encoding and decoding of RTCP Receiver Report packets.

### Constants

#### Packet Types
- `RTCP_SR = 200`: Sender Report packet type
- `RTCP_RR = 201`: Receiver Report packet type

### Methods

#### `__init__(self)`
**Purpose**: Initialize an empty RTCP packet.

**Functionality**:
- Creates an empty bytearray to store the packet data

---

#### `encode_receiver_report(self, ssrc, source_ssrc, fraction_lost, cumulative_lost, extended_seq, jitter, lsr, dlsr)`
**Purpose**: Encode an RTCP Receiver Report packet with reception statistics.

**Parameters**:
- `ssrc` (int): SSRC (Synchronization Source) of this receiver
- `source_ssrc` (int): SSRC of the source being reported on
- `fraction_lost` (int): 8-bit fraction of packets lost (0-255, where 255 = 100%)
- `cumulative_lost` (int): 24-bit cumulative number of packets lost since beginning
- `extended_seq` (int): 32-bit extended highest sequence number received
- `jitter` (int): 32-bit interarrival jitter estimate
- `lsr` (int): 32-bit Last SR timestamp (middle 32 bits of NTP timestamp)
- `dlsr` (int): 32-bit Delay since last SR (in units of 1/65536 seconds)

**Returns**: Encoded packet as bytes

**Packet Structure**:

**Header (8 bytes)**:
- Byte 0: Version (2 bits) + Padding (1 bit) + RC (5 bits)
  - Version = 2
  - Padding = 0
  - RC (Reception Report Count) = 1
- Byte 1: Packet Type = 201 (RR)
- Bytes 2-3: Length in 32-bit words minus 1 (value = 7)
- Bytes 4-7: SSRC of receiver

**Report Block (24 bytes)**:
- Bytes 0-3: SSRC of source
- Byte 4: Fraction lost (8 bits)
- Bytes 5-7: Cumulative packets lost (24 bits, signed)
- Bytes 8-11: Extended highest sequence number
- Bytes 12-15: Interarrival jitter
- Bytes 16-19: Last SR timestamp (LSR)
- Bytes 20-23: Delay since last SR (DLSR)

**Total Packet Size**: 32 bytes (8 header + 24 report block)

---

#### `decode(self, byteStream)`
**Purpose**: Decode an RTCP packet from a byte stream.

**Parameters**:
- `byteStream`: Raw bytes received from network

**Functionality**:
- Stores the byte stream in the packet buffer for later parsing

---

#### `get_packet(self)`
**Purpose**: Return the RTCP packet as bytes.

**Returns**: The complete packet as a bytes object

**Usage**: Used when sending the packet over the network

---

#### `packet_type(self)`
**Purpose**: Extract and return the RTCP packet type.

**Returns**: 
- Integer packet type (200 for SR, 201 for RR)
- `None` if packet is too short

**Functionality**:
- Reads byte 1 of the header
- Returns the packet type value

---

#### `ssrc(self)`
**Purpose**: Extract the SSRC from the packet header.

**Returns**: 
- 32-bit SSRC value as integer
- `None` if packet is too short

**Functionality**:
- Reads bytes 4-7 of the header
- Combines them into a 32-bit integer (big-endian)

---

#### `fraction_lost(self)`
**Purpose**: Extract the fraction lost field from the report block.

**Returns**: 
- 8-bit fraction lost value (0-255)
- `None` if packet is too short

**Interpretation**:
- 0 = 0% packet loss
- 128 = ~50% packet loss
- 255 = 100% packet loss

**Functionality**:
- Reads byte 12 (offset 4 in report block)
- Returns as integer

---

#### `cumulative_lost(self)`
**Purpose**: Extract cumulative packets lost from the report block.

**Returns**: 
- 24-bit signed integer representing total packets lost
- `None` if packet is too short

**Functionality**:
- Reads bytes 13-15 (24-bit value)
- Performs sign extension if negative
- Returns signed integer value

---

#### `extended_seq(self)`
**Purpose**: Extract the extended highest sequence number received.

**Returns**: 
- 32-bit extended sequence number
- `None` if packet is too short

**Functionality**:
- Reads bytes 16-19 of the report block
- Combines into 32-bit integer
- Handles sequence number wraparound (cycles)

---

## RTCP Receiver Report Details

### Purpose of Each Field

1. **SSRC of Receiver**: Identifies which receiver is sending the report
2. **SSRC of Source**: Identifies which RTP stream is being reported on
3. **Fraction Lost**: Recent packet loss rate (since last report)
4. **Cumulative Lost**: Total packets lost since stream started
5. **Extended Sequence Number**: Highest sequence number received (with cycle count)
6. **Jitter**: Statistical variance of packet arrival times
7. **Last SR (LSR)**: Timestamp from last Sender Report received
8. **Delay Since Last SR (DLSR)**: Time elapsed since receiving last SR

### Calculation Examples

#### Fraction Lost
```python
expected = extended_seq - initial_seq
received = total_packets_received
lost = expected - received
fraction = int((lost / expected) * 256) if expected > 0 else 0
fraction = min(255, max(0, fraction))
```

#### Extended Sequence Number
```python
# Handles 16-bit sequence number wraparound
cycles = seq_cycles << 16  # Number of times sequence wrapped
extended_seq = cycles | current_seq
```

#### DLSR (Delay Since Last SR)
```python
# Convert seconds to 1/65536 second units
dlsr = int(delay_seconds * 65536)
```

## Usage Example

### Encoding a Receiver Report
```python
from RtcpPacket import RtcpPacket

rtcp = RtcpPacket()
packet = rtcp.encode_receiver_report(
    ssrc=12345,              # Receiver SSRC
    source_ssrc=67890,       # Source SSRC
    fraction_lost=10,        # ~4% packet loss
    cumulative_lost=50,      # 50 packets lost total
    extended_seq=1000,       # Highest seq received
    jitter=5,                # Jitter estimate
    lsr=0,                   # No SR received yet
    dlsr=0                   # No delay to report
)

# Send packet over UDP
sock.sendto(packet, server_address)
```

### Decoding a Receiver Report
```python
from RtcpPacket import RtcpPacket

# Receive packet
data, addr = sock.recvfrom(1024)

# Decode
rtcp = RtcpPacket()
rtcp.decode(data)

# Extract fields
ptype = rtcp.packet_type()        # Should be 201
ssrc = rtcp.ssrc()                # Receiver SSRC
frac_lost = rtcp.fraction_lost()  # Packet loss fraction
cum_lost = rtcp.cumulative_lost() # Total packets lost
ext_seq = rtcp.extended_seq()     # Highest seq number

print(f"Packet loss: {(frac_lost/256)*100:.2f}%")
print(f"Total lost: {cum_lost} packets")
```

## RFC 3550 Compliance

This implementation follows RFC 3550 specifications:
- Correct packet structure and field sizes
- Proper byte ordering (big-endian/network byte order)
- Standard packet type values
- Correct length calculation

## Integration

This module is used by:
- **Client.py**: Sends periodic receiver reports to the server
- **ServerWorker.py**: Receives and processes receiver reports for adaptive streaming

## Notes

- All multi-byte fields use big-endian (network) byte order
- Packet length is in 32-bit words, minus 1
- Cumulative lost is a signed 24-bit value
- DLSR uses special time units (1/65536 seconds) for precision
- This implementation supports one report block per packet
