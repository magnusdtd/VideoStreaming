# Video Streaming with RTSP and RTP 

This project demonstrates a video streaming application using the Real-Time Streaming Protocol (RTSP) and Real-time Transport Protocol (RTP).

![Sample Client Window](imgs/demo.png)


# Installation Guide

## 1. Install Dependencies

- First, install [uv](https://docs.astral.sh/uv/getting-started/installation/), a fast Python package manager.
- Then, install the project dependencies by running:
  ```sh
  uv sync
  ```

## 2. Launch Server
```sh
uv run server.py 8554
```
## 3. Launch Client
Use sample video:
```sh
uv run clientLauncher.py localhost 8554 25000 MJPEG/movie.Mjpeg
```

Use 1280x720 video:
```sh
uv run clientLauncher.py localhost 8554 25000 MJPEG/sample_1280x720.mjpeg
```



