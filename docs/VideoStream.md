# VideoStream.py Documentation

## Overview
The `VideoStream.py` module provides video frame reading functionality for MJPEG video files. It supports two different MJPEG formats: length-prefixed frames and raw concatenated JPEG images.

## Class: VideoStream

Handles reading and parsing of MJPEG video files.

### Instance Variables

- `filename`: Path to the video file
- `file`: File handle for reading
- `frameNum`: Current frame number (0-indexed)
- `mode`: Format detection ('length_prefixed' or 'raw_mjpeg')
- `frames`: List of pre-parsed frames (for raw_mjpeg mode)

### Methods

#### `__init__(self, filename)`
**Purpose**: Initialize video stream and detect format.

**Parameters**:
- `filename`: Path to MJPEG video file

**Functionality**:
- Opens the video file
- Auto-detects format by examining first 5 bytes
- **Length-prefixed format**: First 5 bytes are ASCII digits indicating frame length
- **Raw MJPEG format**: Concatenated JPEG images with SOI/EOI markers
- Initializes frame counter
- Pre-loads frames if raw MJPEG format

**Format Detection**:
```python
header = file.read(5)
if header.isdigit():
    mode = 'length_prefixed'
else:
    mode = 'raw_mjpeg'
    _load_raw_mjpeg_frames()
```

**Error Handling**:
- Raises `IOError` if file cannot be opened
- Raises `IOError` if file is empty

---

#### `_load_raw_mjpeg_frames(self)`
**Purpose**: Load concatenated JPEG frames from a raw MJPEG file.

**Functionality**:
- Reads entire file into memory
- Scans for JPEG SOI (Start of Image) markers: `0xFFD8`
- Scans for JPEG EOI (End of Image) markers: `0xFFD9`
- Treats each `[SOI ... EOI]` region as one frame
- Stores all frames in a list

**Algorithm**:
```python
while True:
    start = data.find(b'\xff\xd8', i)  # Find SOI
    if start == -1: break
    end = data.find(b'\xff\xd9', start)  # Find EOI
    if end == -1: break
    frame = data[start:end + 2]  # Include EOI bytes
    frames.append(frame)
    i = end + 2
```

**Notes**:
- Handles truncated last frame gracefully
- Closes file after loading (data is in memory)

---

#### `nextFrame(self)`
**Purpose**: Get next frame as bytes, supporting both MJPEG formats.

**Returns**: 
- Frame data as bytes
- Empty bytes (`b''`) if no more frames

**Functionality**:

**Length-prefixed mode**:
1. Read 5 bytes to get frame length
2. Read that many bytes for the frame
3. Increment frame counter
4. Return frame data

**Raw MJPEG mode**:
1. Check if more frames available
2. Get frame from pre-loaded list
3. Increment frame counter
4. Return frame data

**Example**:
```python
# Length-prefixed: "00512[512 bytes of JPEG]"
# Raw MJPEG: "\xff\xd8...[JPEG data]...\xff\xd9"
```

---

#### `frameNbr(self)`
**Purpose**: Get current frame number.

**Returns**: Integer frame number (0-indexed)

**Usage**: Track playback position

---

## Supported Formats

### 1. Length-Prefixed Format
**Structure**:
```
[5 ASCII digits][JPEG bytes][5 ASCII digits][JPEG bytes]...
```

**Example**:
```
00512[512 bytes]01024[1024 bytes]...
```

**Characteristics**:
- Each frame prefixed with 5-digit length
- Sequential reading
- Memory efficient

### 2. Raw MJPEG Format
**Structure**:
```
[JPEG image 1][JPEG image 2][JPEG image 3]...
```

**Example**:
```
\xff\xd8...\xff\xd9\xff\xd8...\xff\xd9...
```

**Characteristics**:
- Concatenated JPEG images
- No length prefix
- Requires pre-parsing
- All frames loaded into memory

## JPEG Markers

- **SOI (Start of Image)**: `0xFFD8`
- **EOI (End of Image)**: `0xFFD9`

## Integration

Used by:
- **ServerWorker.py**: Reads frames for RTP streaming

## Notes

- Frame numbering starts at 0
- Supports variable frame sizes
- No audio support
- JPEG format only
