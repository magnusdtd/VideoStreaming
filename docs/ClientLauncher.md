# ClientLauncher.py Documentation

## Overview
The `ClientLauncher.py` module serves as the entry point for the RTP video streaming client application. It handles command-line argument parsing and initializes the client GUI.

## Dependencies
- **sys**: Command-line argument handling
- **tkinter.Tk**: GUI root window

## Modules
- **Client**: Main client class from Client.py module

## Functionality

### Command-Line Arguments
The launcher expects exactly 4 command-line arguments:

1. **Server_name**: IP address or hostname of the RTSP server
2. **Server_port**: Port number for RTSP signaling (TCP)
3. **RTP_port**: Port number for receiving RTP packets (UDP)
4. **Video_file**: Name of the video file to stream from the server

### Main Execution Flow

1. **Argument Parsing**:
   - Attempts to read 4 command-line arguments
   - If arguments are missing or invalid, displays usage message

2. **GUI Initialization**:
   - Creates Tkinter root window
   - Instantiates Client object with parsed parameters
   - Sets window title to "RTPClient"

3. **Application Start**:
   - Enters Tkinter main event loop
   - Application runs until user closes the window

### Error Handling
- Catches exceptions during argument parsing
- Displays usage instructions if arguments are incorrect

## Notes

- This is a simple launcher script with minimal error handling
- Arguments are passed as strings; validation occurs in the Client class
- The script does not validate argument types or ranges
- GUI window title is hardcoded as "RTPClient"
- Application exits when the GUI window is closed

## Integration

This launcher works in conjunction with:
- **Client.py**: Main client implementation
- **Server.py**: RTSP/RTP server (must be running before launching client)
- **Video files**: MJPEG format video files on the server
