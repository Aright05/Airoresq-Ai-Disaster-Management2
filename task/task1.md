# Task 1 – AI Human Detection Engine

## Objective

Build the first AIRORESq model module to detect visible humans in drone images and videos.

## 1. Input

- A drone image (`.jpg` / `.png`) or recorded video (`.mp4`).
- For the first prototype, use recorded footage. Live drone integration is out of scope for this task.

![Drone footage input reference](../img/Screenshot%202026-12-06%20013425.png)

## 2. What the model should do

1. Read the input image or video.
2. For video, extract and process frames.
3. Detect visible humans in each image/frame.
4. Draw a coloured bounding box around each detection.
5. Display a confidence score and the number of detected people in the current frame.

![Human detection reference](../img/Screenshot%202026-12-06%20013859.png)

## 3. Expected Output

- An image with detected humans marked by bounding boxes.
- An annotated video showing detections frame by frame.
- A frame-wise human count and detection confidence values.

**Note:** Counting detections in each frame is not the same as counting unique people across an entire video. Unique-person counting requires object tracking and will be a later improvement.

![Expected annotated output reference](../img/Screenshot%202026-12-06%20013918.png)

## 4. Recommended Technologies

| Purpose | Technology |
|---|---|
| Programming language | Python |
| Deep-learning framework | PyTorch |
| Object detection model | Evaluate YOLO26n and RF-DETR Nano; select after testing and licence review |
| Image and video processing | OpenCV |
| Initial aerial dataset | VisDrone (check dataset terms before use) |
| Later object tracking | ByteTrack or BoT-SORT |

## 5. Completion Criteria

The task is complete when the team can run a Python script on a sample drone image and video and produce the annotated image/video with bounding boxes, confidence values and frame-wise human counts.

**Scope for this task:** Human detection only. Do not include survivor health assessment, floor estimation, GPS localization, thermal analysis, rescue assignment or frontend development yet.
