# BÁO CÁO ĐỒ ÁN: VIDEO STREAMING VỚI RTSP VÀ RTP

## 1. TỔNG QUAN DỰ ÁN

Dự án này thực hiện một hệ thống streaming video sử dụng giao thức RTSP (Real-Time Streaming Protocol) cho kênh điều khiển và RTP (Real-Time Transport Protocol) cho kênh truyền tải media. Hệ thống cho phép client kết nối đến server, điều khiển việc phát video (play, pause, teardown) và nhận các frame video được đóng gói trong các RTP packet qua UDP.

---

## 2. CÁC KIẾN THỨC ỨNG DỤNG

### 2.1. Socket Programming

**Kiến thức:**
- **TCP Socket**: Sử dụng cho kênh RTSP điều khiển, đảm bảo độ tin cậy và thứ tự gói tin
- **UDP Socket**: Sử dụng cho kênh RTP truyền tải media, ưu tiên tốc độ và độ trễ thấp

**Ứng dụng trong dự án:**
- Client tạo TCP socket để kết nối đến server RTSP (`socket.AF_INET, socket.SOCK_STREAM`)
- Client tạo UDP socket để nhận RTP packets (`socket.AF_INET, socket.SOCK_DGRAM`)
- Server tạo TCP socket để lắng nghe kết nối RTSP và UDP socket để gửi RTP packets

### 2.2. RTSP Protocol (RFC 2326)

**Kiến thức:**
- RTSP là giao thức điều khiển streaming media, hoạt động ở tầng ứng dụng
- Sử dụng TCP để đảm bảo độ tin cậy
- Các lệnh chính: SETUP, PLAY, PAUSE, TEARDOWN

**Cấu trúc RTSP Request:**
```
SETUP movie.Mjpeg RTSP/1.0
CSeq: 1
Transport: RTP/UDP; client_port=25000
```

**Cấu trúc RTSP Response:**
```
RTSP/1.0 200 OK
CSeq: 1
Session: 123456
```

**Ứng dụng trong dự án:**
- Client gửi các RTSP request với các header bắt buộc (CSeq, Transport, Session)
- Server xử lý và phản hồi với mã trạng thái (200 OK, 404, 500)
- Quản lý session ID để theo dõi kết nối

### 2.3. RTP Protocol (RFC 3550)

**Kiến thức:**
- RTP là giao thức truyền tải real-time media qua UDP
- RTP packet header gồm 12 bytes với các trường:
  - **Version (V)**: 2 bits - phiên bản RTP (thường là 2)
  - **Padding (P)**: 1 bit - có padding hay không
  - **Extension (X)**: 1 bit - có extension header hay không
  - **CSRC Count (CC)**: 4 bits - số lượng CSRC identifiers
  - **Marker (M)**: 1 bit - đánh dấu frame cuối cùng
  - **Payload Type (PT)**: 7 bits - loại payload (26 cho MJPEG)
  - **Sequence Number**: 16 bits - số thứ tự packet
  - **Timestamp**: 32 bits - thời gian gửi packet
  - **SSRC**: 32 bits - Synchronization Source identifier

**Cấu trúc RTP Packet:**
```
[12-byte Header][Payload Data]
```

**Ứng dụng trong dự án:**
- Server đóng gói mỗi frame JPEG thành RTP packet
- Client giải mã RTP packet để lấy frame data
- Xử lý fragmentation cho frame lớn hơn MTU (1200 bytes)

### 2.4. RTCP Protocol (RFC 3550)

**Kiến thức:**
- RTCP (Real-time Control Protocol) là companion protocol của RTP
- Cung cấp feedback về chất lượng transmission (QoS monitoring)
- Receiver Report (RR) packet chứa thông tin về packet loss, jitter, delay
- RTCP packets được gửi định kỳ (thường 5% bandwidth của RTP stream)

**Cấu trúc RTCP Receiver Report:**
- **Header (8 bytes)**:
  - Version (2 bits), Padding (1 bit), RC - Reception Count (5 bits)
  - Packet Type (8 bits) = 201 (RR)
  - Length (16 bits) - length in 32-bit words minus 1
  - SSRC (32 bits) - SSRC của receiver
- **Report Block (24 bytes)**:
  - SSRC of source (32 bits)
  - Fraction lost (8 bits) - tỷ lệ packet loss (0-255)
  - Cumulative packets lost (24 bits) - tổng số packet đã mất
  - Extended highest sequence number (32 bits)
  - Interarrival jitter (32 bits)
  - Last SR timestamp (32 bits)
  - Delay since last SR (32 bits)

**Ứng dụng trong dự án:**
- Client gửi RTCP Receiver Reports định kỳ (mỗi 5 giây) đến server
- Server nhận và parse RTCP reports để extract packet loss rate
- Server điều chỉnh frame rate adaptively dựa trên packet loss
- RTCP socket sử dụng UDP (có port là RTP port + 1)

### 2.5. Bit Manipulation

**Kiến thức:**
- Xử lý bit-level để đóng gói các trường vào RTP header
- Network byte order (big-endian) cho multi-byte values
- Bit shifting và masking để set/get các bit cụ thể

**Ví dụ trong code:**
```python
# Byte 0: V(2 bits) + P(1 bit) + X(1 bit) + CC(4 bits)
header[0] = (version << 6) | (padding << 5) | (extension << 4) | cc

# Byte 1: Marker(1 bit) + PT(7 bits)
header[1] = (marker << 7) | pt

# Sequence number (16 bits) - big endian
header[2] = (seqnum >> 8) & 0xFF
header[3] = seqnum & 0xFF
```

### 2.6. Threading và Concurrency

**Kiến thức:**
- Multi-threading để xử lý đồng thời nhiều tác vụ
- Producer-Consumer pattern với queue
- Thread synchronization với Event objects

**Ứng dụng trong dự án:**
- **RTP Receiver Thread**: Nhận RTP packets từ server (producer)
- **UI Consumer Thread**: Hiển thị frames từ queue lên GUI (consumer)
- **Queue Monitor Thread**: Theo dõi kích thước queue và điều khiển PLAY/PAUSE
- **RTSP Reply Thread**: Nhận và xử lý RTSP responses
- **RTCP Sender Thread (Client)**: Gửi Receiver Reports định kỳ
- **RTCP Receiver Thread (Server)**: Nhận và xử lý Receiver Reports

### 2.7. State Machine

**Kiến thức:**
- Quản lý trạng thái của client và server
- Chuyển đổi trạng thái hợp lệ: INIT → READY → PLAYING → READY

**Trạng thái Client:**
- `INIT`: Khởi tạo, chưa setup
- `READY`: Đã setup, sẵn sàng play hoặc pause
- `PLAYING`: Đang phát video

**Ứng dụng:**
- Kiểm tra trạng thái trước khi thực hiện các lệnh RTSP
- Đảm bảo flow điều khiển đúng thứ tự

### 2.8. MJPEG Format & Hỗ Trợ Đa Định Dạng trong VideoStream

**Kiến thức:**
- MJPEG là định dạng video gồm chuỗi các frame JPEG.
- Có 2 cách đóng gói frame phổ biến khi truyền/ghi file:
  - **length_prefixed**: Mỗi frame có header 5 bytes (ASCII digit) chứa kích thước frame, tiếp theo là dữ liệu JPEG.
  - **raw_mjpeg**: Các frame JPEG nối liên tiếp nhau, không header, nhận diện bởi JPEG markers (Start = `\xff\xd8`, End = `\xff\xd9`).

**Hỗ trợ trong lớp VideoStream (server):**
- Tự động phát hiện định dạng khi mở file:
  - Nếu 5 byte đầu tiên là số (`header.isdigit()`): Đọc theo dạng `length_prefixed`.
  - Nếu không: Quét file tìm từng frame từ marker SOI tới marker EOI (`raw_mjpeg`).
- Khi đọc frame:
  - Ở `length_prefixed`: Đọc 5 byte lấy kích thước, rồi đọc đúng số byte của frame.
  - Ở `raw_mjpeg`: Trích toàn bộ frame từ SOI đến EOI từ bộ nhớ.

**Ứng dụng:**
- Server đọc và gửi từng frame MJPEG cho client, bất kể file theo format kiểu nào (tự động detect).
- Client nhận từng frame JPEG (không cần quan tâm format gốc của file) và hiển thị.

**Ví dụ phân biệt trong code:**
```python
header = self.file.read(5)
if header.isdigit():
    self.mode = 'length_prefixed'
    self.file.seek(0)
else:
    self.mode = 'raw_mjpeg'
    self.file.seek(0)
    self._load_raw_mjpeg_frames()
```
**Kết quả:** Đảm bảo hệ thống tương thích tốt với cả hai định dạng MJPEG phổ biến.

### 2.9. GUI với Tkinter

**Kiến thức:**
- Tkinter là thư viện GUI của Python
- PIL/Pillow để xử lý và hiển thị hình ảnh

**Ứng dụng:**
- Tạo giao diện với các nút: Setup, Play, Pause, Teardown
- Hiển thị video frame trên Label widget
- Thread-safe UI updates với `master.after()`

---

## 3. CÁC VẤN ĐỀ TRONG BÀI TOÁN VÀ CÁCH GIẢI QUYẾT

### 3.1. Vấn đề: Triển khai RTSP Client Protocol

**Mô tả vấn đề:**
- Cần triển khai đầy đủ các lệnh RTSP: SETUP, PLAY, PAUSE, TEARDOWN
- Phải quản lý CSeq (sequence number) tăng dần
- Phải xử lý và lưu Session ID từ server response
- Phải gửi đúng headers cho từng loại request

**Cách giải quyết:**
1. **Tạo RTSP Request đúng format:**
   ```python
   # SETUP request
   request = f"SETUP {self.fileName} RTSP/1.0\nCSeq: {self.rtspSeq}\nTransport: RTP/UDP client_port {self.rtpPort}\n"
   
   # PLAY/PAUSE/TEARDOWN request
   request = f"PLAY {self.fileName} RTSP/1.0\nCSeq: {self.rtspSeq}\nSession: {self.sessionId}\n"
   ```

2. **Quản lý CSeq:**
   - Tăng `self.rtspSeq` trước mỗi request
   - Kiểm tra CSeq trong response để đảm bảo matching

3. **Quản lý Session ID:**
   - Parse Session ID từ SETUP response
   - Sử dụng Session ID cho tất cả các request sau SETUP

4. **State Machine:**
   - Chỉ cho phép SETUP khi state = INIT
   - Chỉ cho phép PLAY khi state = READY
   - Chỉ cho phép PAUSE khi state = PLAYING
   - Chỉ cho phép TEARDOWN khi state != INIT

### 3.2. Vấn đề: RTP Packetization và Fragmentation

**Mô tả vấn đề:**
- Frame JPEG có thể lớn hơn MTU (Maximum Transmission Unit) của mạng
- UDP packet thường có giới hạn ~1500 bytes (Ethernet MTU)
- Cần fragment frame lớn thành nhiều RTP packets
- Tất cả fragments của cùng một frame phải có cùng timestamp
- Chỉ fragment cuối cùng có marker bit = 1

**Cách giải quyết:**
1. **Kiểm tra kích thước frame:**
   ```python
   MAX_RTP_PAYLOAD = 1200  # Giới hạn payload để tránh vượt MTU
   ```

2. **Fragmentation logic:**
   ```python
   if total_length <= self.MAX_RTP_PAYLOAD:
       # Single packet - gửi toàn bộ frame
       marker = 1
   else:
       # Multi-packet - chia frame thành nhiều fragments
       offset = 0
       while offset < total_length:
           fragment = frame_data[offset:offset+MAX_RTP_PAYLOAD]
           marker = 1 if (offset + len(fragment) >= total_length) else 0
           # Gửi fragment với cùng timestamp
   ```

3. **Timestamp consistency:**
   - Tất cả fragments của cùng frame dùng chung một timestamp
   - Timestamp được tạo trước khi bắt đầu fragmentation

4. **Sequence number:**
   - Mỗi RTP packet (kể cả fragment) có sequence number riêng, tăng dần

### 3.3. Vấn đề: RTP Frame Reassembly ở Client

**Mô tả vấn đề:**
- Client nhận các RTP packets (có thể là fragments)
- Cần reassemble các fragments thành frame hoàn chỉnh
- Phải xử lý packet loss (mất gói)
- Phải xác định khi nào frame hoàn chỉnh (marker bit = 1)

**Cách giải quyết:**
1. **Reassembly state tracking:**
   ```python
   self.expectedSeq = None  # Sequence number mong đợi
   self.currentFrameTimestamp = None  # Timestamp của frame hiện tại
   self.currentFrameBuffer = bytearray()  # Buffer chứa frame đang build
   ```

2. **Xử lý sequence number:**
   - Khởi tạo `expectedSeq` từ packet đầu tiên
   - Phát hiện gap (packet loss): nếu `seqNum != expectedSeq`, drop frame đang build
   - Cập nhật `expectedSeq = seqNum + 1` sau mỗi packet

3. **Xử lý timestamp:**
   - Timestamp mới = frame mới bắt đầu
   - Reset buffer khi timestamp thay đổi

4. **Xử lý marker bit:**
   - Khi `marker == 1`: frame hoàn chỉnh, đưa vào queue
   - Reset buffer và timestamp sau khi hoàn thành frame

### 3.4. Vấn đề: Client-Side Caching và Jitter Reduction

**Mô tả vấn đề:**
- Network jitter gây ra độ trễ không đều giữa các frame
- Cần buffer frames trước khi play để giảm jitter
- Cần quản lý buffer size để tránh overflow
- Cần tự động điều chỉnh PLAY/PAUSE dựa trên buffer level

**Cách giải quyết:**
1. **Frame Queue:**
   ```python
   self.frameQueue = queue.Queue(maxsize=self.N)  # N = 100 frames
   ```

2. **Pre-buffering flow:**
   - Khi SETUP thành công → tự động gửi PLAY để bắt đầu buffering
   - RTP receiver thread (producer) nhận frames và đưa vào queue
   - Hiển thị message "Pre-buffering... (X/100 frames)"
   - Khi queue đầy (100 frames) → gửi PAUSE đến server

3. **Playback flow:**
   - Khi user click PLAY → UI consumer thread bắt đầu lấy frames từ queue
   - Display frames với FPS cố định (20 FPS)
   - Queue monitor thread theo dõi buffer level

4. **Adaptive buffering:**
   ```python
   QUEUE_REFILL_THRESHOLD = 90
   
   # Nếu queue < 90 và server đang pause → gửi PLAY để refill
   if queueSize < QUEUE_REFILL_THRESHOLD and not serverPlaying:
       sendRtspRequest(PLAY)
   
   # Nếu queue >= 100 và server đang play → gửi PAUSE
   if queueSize >= N and serverPlaying:
       sendRtspRequest(PAUSE)
   ```

5. **Thread coordination:**
   - **Producer (RTP receiver)**: Nhận packets, reassemble, đưa vào queue
   - **Consumer (UI display)**: Lấy frames từ queue, hiển thị với timing đúng
   - **Monitor**: Theo dõi queue size, điều khiển server PLAY/PAUSE

### 3.5. Vấn đề: Thread Safety và Synchronization

**Mô tả vấn đề:**
- Nhiều threads hoạt động đồng thời (RTP receiver, UI consumer, queue monitor, RTSP handler)
- Cần đảm bảo thread-safe khi truy cập shared resources (queue, state variables)
- UI updates phải được thực hiện trên main thread

**Cách giải quyết:**
1. **Thread-safe Queue:**
   - Sử dụng `queue.Queue` (thread-safe by design)
   - `put()` và `get()` tự động handle locking

2. **UI Updates:**
   ```python
   # Update UI từ background thread
   self.master.after(0, lambda f=frameData: self.updateMovie(f))
   ```
   - `master.after(0, ...)` đảm bảo callback chạy trên main thread

3. **Event-based coordination:**
   ```python
   self.playEvent = threading.Event()  # Để signal stop
   ```

4. **State flags:**
   ```python
   self.isPlaying = False  # Flag để control UI consumer thread
   self.isBuffering = False  # Flag để control buffering
   self.serverPlaying = False  # Track server state
   ```

### 3.6. Vấn đề: Error Handling và Robustness

**Mô tả vấn đề:**
- Xử lý các lỗi: connection failed, file not found, packet loss
- Xử lý timeout khi nhận RTP packets
- Xử lý queue full/empty
- Cleanup resources khi teardown

**Cách giải quyết:**
1. **Connection errors:**
   ```python
   try:
       self.rtspSocket.connect((self.serverAddr, self.serverPort))
   except:
       tkMessageBox.showwarning('Connection Failed', ...)
   ```

2. **Socket timeout:**
   ```python
   self.rtpSocket.settimeout(0.5)  # 0.5 second timeout
   try:
       data = self.rtpSocket.recv(20480)
   except socket.timeout:
       continue  # Timeout is normal, continue listening
   ```

3. **Queue handling:**
   ```python
   try:
       self.frameQueue.put(frameData, timeout=1.0)
   except queue.Full:
       print("Queue full! Dropping frame")
   ```

4. **Cleanup:**
   - Đóng sockets khi teardown
   - Stop tất cả threads
   - Clear queue

### 3.7. Vấn đề: Network Adaptive Control và Quality Analysis

**Mô tả vấn đề:**
- Cần theo dõi chất lượng mạng (packet loss) trong quá trình streaming
- Cần điều chỉnh tốc độ gửi frame dựa trên tình trạng mạng để tránh congestion
- Cần triển khai RTCP (Real-time Control Protocol) để client gửi feedback về server
- Server cần nhận và xử lý RTCP reports để điều chỉnh frame rate adaptively

**Cách giải quyết:**

1. **RTCP Protocol Implementation (RtcpPacket.py):**
   - Triển khai RTCP Receiver Report (RR) packet theo RFC 3550
   - Cấu trúc packet gồm:
     - **Header (8 bytes)**: Version, Padding, RC, Packet Type, Length, SSRC
     - **Report Block (24 bytes)**: SSRC source, Fraction lost, Cumulative lost, Extended seq, Jitter, LSR, DLSR
   ```python
   # Encode RTCP Receiver Report
   rtcpPacket.encode_receiver_report(
       ssrc=clientSSRC,
       source_ssrc=serverSSRC,
       fraction_lost=fraction_lost,  # 0-255
       cumulative_lost=cumulative_lost,
       extended_seq=extended_seq,
       jitter=jitter,
       lsr=lsr,
       dlsr=dlsr
   )
   ```

2. **Client-Side Packet Loss Tracking (Client.py):**
   - Theo dõi sequence numbers để phát hiện packet loss
   - Tính toán statistics:
     ```python
     # Track expected sequence number
     if seqNum != self.expectedSeq:
         lostCount = seqDiff - 1
         self.totalPacketsLost += lostCount
     ```
   - Tính fraction lost (8-bit, 0-255) cho mỗi reporting interval
   - Gửi RTCP Receiver Reports định kỳ (mỗi 5 giây) đến server

3. **RTCP Socket Setup:**
   - Client tạo UDP socket cho RTCP (thường là RTP port + 1)
   - Server tạo UDP socket để nhận RTCP reports (server RTSP port + 1)
   ```python
   # Client
   self.rtcpSocket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
   self.rtcpSocket.bind(('', self.rtpPort + 1))
   
   # Server
   rtcpPort = serverPort + 1
   self.rtcpSocket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
   self.rtcpSocket.bind(('', rtcpPort))
   ```

4. **Server-Side Adaptive Frame Rate Control (ServerWorker.py):**
   - Nhận RTCP Receiver Reports từ client trong thread riêng
   - Extract packet loss rate từ fraction_lost field
   - Điều chỉnh frame interval dựa trên loss rate:
     ```python
     # Adaptive strategy với 4 mức:
     if packet_loss_rate < 1%:      # Good network
         frame_interval = MIN (100 FPS)
     elif packet_loss_rate < 5%:    # Moderate congestion
         frame_interval = MIN * (1 + ratio)  # Linear interpolation
     elif packet_loss_rate < 10%:   # High congestion
         frame_interval = MIN * (2 + 3*ratio)  # More aggressive
     else:                          # Very high congestion
         frame_interval = MAX (10 FPS)
     ```
   - Frame interval được điều chỉnh động trong khoảng 0.01s (100 FPS) đến 0.1s (10 FPS)

5. **Threading Architecture:**
   - **Client RTCP Thread**: Gửi Receiver Reports định kỳ
   - **Server RTCP Thread**: Nhận và xử lý Receiver Reports
   - Thread-safe với socket checks và state validation

6. **Error Handling:**
   - Xử lý socket timeout khi nhận RTCP reports
   - Kiểm tra socket validity trước khi gọi recvfrom()
   - Cleanup socket khi TEARDOWN

**Lợi ích:**
- Tự động điều chỉnh chất lượng stream dựa trên tình trạng mạng
- Giảm packet loss bằng cách giảm frame rate khi mạng bị congestion
- Tăng frame rate khi mạng tốt để tận dụng bandwidth
- Cung cấp feedback loop giữa client và server để tối ưu QoS

---

## 4. KẾT QUẢ ĐẠT ĐƯỢC

![Alt text](../imgs/demo.png "Optional title")

Giao diện của ứng dụng, có dòng "Pre-buffering" ở góc dưới bên trái thể hiện quá trình số lượng các frame trong queue.

### 4.1. RTSP Client Protocol
✅ Triển khai đầy đủ SETUP, PLAY, PAUSE, TEARDOWN  
✅ Quản lý CSeq và Session ID đúng chuẩn  
✅ State machine đảm bảo flow điều khiển hợp lệ  
✅ Xử lý RTSP responses và error codes

### 4.2. RTP Packetization
✅ Đóng gói RTP packet đúng format (12-byte header)  
✅ Fragmentation cho frames lớn hơn MTU  
✅ Timestamp và marker bit được set đúng  
✅ Sequence number tăng dần

### 4.3. HD Video Streaming
✅ Hỗ trợ fragmentation cho video HD (720p/1080p)  
✅ Frame reassembly ở client  
✅ Xử lý packet loss (drop incomplete frames)  
✅ Smooth playback với timing đúng

### 4.4. Client-Side Caching
✅ Pre-buffering N frames (N=100) sau SETUP  
✅ Adaptive buffering: tự động PLAY/PAUSE dựa trên buffer level  
✅ Giảm jitter và đảm bảo smooth playback  
✅ Queue management với threshold-based control

### 4.5. Network Adaptive Control & Quality Analysis
✅ Triển khai RTCP (Real-time Control Protocol) theo RFC 3550  
✅ Client-side packet loss tracking và statistics  
✅ RTCP Receiver Reports gửi định kỳ từ client đến server  
✅ Server-side adaptive frame rate control dựa trên packet loss  
✅ Tự động điều chỉnh frame interval (10-100 FPS) theo tình trạng mạng  
✅ Thread-safe RTCP receiver/sender với error handling  
✅ Socket management và cleanup khi TEARDOWN

---

## 5. KẾT LUẬN

Dự án đã thành công triển khai một hệ thống video streaming hoàn chỉnh sử dụng RTSP và RTP. Các vấn đề chính đã được giải quyết:

1. **Protocol Implementation**: RTSP client và RTP packetization đúng chuẩn RFC
2. **HD Support**: Fragmentation và reassembly cho video độ phân giải cao
3. **Quality of Service**: Client-side caching giảm jitter và đảm bảo smooth playback
4. **Network Adaptive Control**: RTCP-based quality monitoring và adaptive frame rate control
5. **Robustness**: Error handling và thread safety đảm bảo hệ thống ổn định

Hệ thống có thể stream video MJPEG với chất lượng tốt, hỗ trợ điều khiển play/pause, tự động điều chỉnh buffer để tối ưu trải nghiệm người dùng, và tự động điều chỉnh frame rate dựa trên tình trạng mạng để tối ưu chất lượng streaming.

---

## 6. TÀI LIỆU THAM KHẢO

1. RFC 2326 - Real Time Streaming Protocol (RTSP)
2. RFC 3550 - RTP: A Transport Protocol for Real-Time Applications
3. RFC 2435 - RTP Payload Format for JPEG-compressed Video
4. Python Socket Programming Documentation
5. Python Threading Documentation
