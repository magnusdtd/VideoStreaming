"""
RTCP (Real-time Control Protocol) Packet implementation.
Implements Receiver Report (RR) packets for RTP quality feedback.
RFC 3550 Section 6.4.1
"""

class RtcpPacket:
    """RTCP Receiver Report packet."""
    
    # RTCP packet types
    RTCP_SR = 200  # Sender Report
    RTCP_RR = 201  # Receiver Report
    
    def __init__(self):
        self.packet = bytearray()
    
    def encode_receiver_report(
        self,
        ssrc,  # SSRC of this receiver
        source_ssrc,  # SSRC of the source being reported
        fraction_lost,  # 8-bit fraction of packets lost (0-255)
        cumulative_lost,  # 24-bit cumulative number of packets lost
        extended_seq,  # 32-bit extended highest sequence number received
        jitter,  # 32-bit interarrival jitter
        lsr,  # 32-bit Last SR timestamp (NTP timestamp, middle 32 bits)
        dlsr  # 32-bit Delay since last SR (in 1/65536 seconds)
    ):
        """
        Encode an RTCP Receiver Report packet.
        
        RTCP RR packet structure:
        - Header (8 bytes):
          * Version (2 bits) = 2
          * Padding (1 bit) = 0
          * RC (Reception Report Count) (5 bits) = 1 (one report block)
          * Packet Type (8 bits) = 201 (RR)
          * Length (16 bits) = length in 32-bit words minus 1
          * SSRC (32 bits) = SSRC of this receiver
        - Report Block (24 bytes):
          * SSRC of source (32 bits)
          * Fraction lost (8 bits)
          * Cumulative packets lost (24 bits)
          * Extended highest sequence number (32 bits)
          * Interarrival jitter (32 bits)
          * Last SR timestamp (32 bits)
          * Delay since last SR (32 bits)
        """
        # Header: 8 bytes
        header = bytearray(8)
        
        # Byte 0: Version (2) + Padding (0) + RC (1 report block)
        header[0] = (2 << 6) | (0 << 5) | 1
        
        # Byte 1: Packet Type (RR = 201)
        header[1] = self.RTCP_RR
        
        # Bytes 2-3: Length in 32-bit words minus 1
        # Total packet = 8 (header) + 24 (report block) = 32 bytes = 8 words
        # Length = 8 - 1 = 7
        length = 7
        header[2] = (length >> 8) & 0xFF
        header[3] = length & 0xFF
        
        # Bytes 4-7: SSRC of this receiver
        header[4] = (ssrc >> 24) & 0xFF
        header[5] = (ssrc >> 16) & 0xFF
        header[6] = (ssrc >> 8) & 0xFF
        header[7] = ssrc & 0xFF
        
        # Report Block: 24 bytes
        report_block = bytearray(24)
        
        # Bytes 0-3: SSRC of source
        report_block[0] = (source_ssrc >> 24) & 0xFF
        report_block[1] = (source_ssrc >> 16) & 0xFF
        report_block[2] = (source_ssrc >> 8) & 0xFF
        report_block[3] = source_ssrc & 0xFF
        
        # Byte 4: Fraction lost (8 bits)
        report_block[4] = fraction_lost & 0xFF
        
        # Bytes 5-7: Cumulative packets lost (24 bits, signed)
        # Store as 24-bit signed integer
        if cumulative_lost < 0:
            cumulative_lost = cumulative_lost & 0x7FFFFF  # Keep only 24 bits, sign extend
        report_block[5] = (cumulative_lost >> 16) & 0xFF
        report_block[6] = (cumulative_lost >> 8) & 0xFF
        report_block[7] = cumulative_lost & 0xFF
        
        # Bytes 8-11: Extended highest sequence number
        report_block[8] = (extended_seq >> 24) & 0xFF
        report_block[9] = (extended_seq >> 16) & 0xFF
        report_block[10] = (extended_seq >> 8) & 0xFF
        report_block[11] = extended_seq & 0xFF
        
        # Bytes 12-15: Interarrival jitter
        report_block[12] = (jitter >> 24) & 0xFF
        report_block[13] = (jitter >> 16) & 0xFF
        report_block[14] = (jitter >> 8) & 0xFF
        report_block[15] = jitter & 0xFF
        
        # Bytes 16-19: Last SR timestamp (LSR)
        report_block[16] = (lsr >> 24) & 0xFF
        report_block[17] = (lsr >> 16) & 0xFF
        report_block[18] = (lsr >> 8) & 0xFF
        report_block[19] = lsr & 0xFF
        
        # Bytes 20-23: Delay since last SR (DLSR)
        report_block[20] = (dlsr >> 24) & 0xFF
        report_block[21] = (dlsr >> 16) & 0xFF
        report_block[22] = (dlsr >> 8) & 0xFF
        report_block[23] = dlsr & 0xFF
        
        self.packet = header + report_block
        return self.packet
    
    def decode(self, byteStream):
        """Decode an RTCP packet."""
        self.packet = bytearray(byteStream)
    
    def get_packet(self):
        """Return the RTCP packet as bytes."""
        return bytes(self.packet)
    
    def packet_type(self):
        """Return RTCP packet type."""
        if len(self.packet) < 2:
            return None
        return int(self.packet[1])
    
    def ssrc(self):
        """Return SSRC from header."""
        if len(self.packet) < 8:
            return None
        return int(
            (self.packet[4] << 24) |
            (self.packet[5] << 16) |
            (self.packet[6] << 8) |
            self.packet[7]
        )
    
    def fraction_lost(self):
        """Extract fraction lost from report block."""
        if len(self.packet) < 13:
            return None
        # Report block starts at byte 8, fraction lost is at byte 12 (offset 4)
        return int(self.packet[12])
    
    def cumulative_lost(self):
        """Extract cumulative packets lost from report block."""
        if len(self.packet) < 16:
            return None
        # Cumulative lost is at bytes 13-15 (24-bit signed integer)
        val = (self.packet[13] << 16) | (self.packet[14] << 8) | self.packet[15]
        # Sign extend if negative
        if val & 0x800000:
            val = val | 0xFF000000
        return val
    
    def extended_seq(self):
        """Extract extended highest sequence number."""
        if len(self.packet) < 20:
            return None
        # Extended seq is at bytes 16-19
        return int(
            (self.packet[16] << 24) |
            (self.packet[17] << 16) |
            (self.packet[18] << 8) |
            self.packet[19]
        )
