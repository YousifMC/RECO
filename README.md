# Face Recognition Flask App

A simple Flask web application for face recognition using the `face_recognition` library.

## Features

- Upload an image and detect faces
- Recognize faces against a database of known persons
- Display results with bounding boxes and names

## Requirements

- Python 3.x
- Flask
- face_recognition
- OpenCV (cv2)
- numpy
- Pillow

## Installation

1. Clone or download this repository
2. Install the required packages:

```bash
pip install flask face_recognition opencv-python numpy pillow
```

## Usage

1. Place images of known people in the `known_faces` directory. 
   - The filename (without extension) will be used as the person's name.
   - Supported formats: .jpg, .jpeg, .png
   - Example: `known_faces/john.jpg` will be recognized as "John"

2. Run the Flask application:

```bash
python app.py
```

3. Open your web browser and go to `http://localhost:5000`

4. Upload an image containing faces to recognize.

### ESP32-CAM Integration
- Point the ESP32-CAM request URL to `http://<server-ip>:5000/recognize`
- Send raw JPEG bytes in the POST body with `Content-Type: image/jpeg`
- The server will return JSON with detected face names and a result image URL

## How It Works

- The application loads all known face encodings at startup from the `known_faces` directory.
- When an image is uploaded, it detects faces and computes their encodings.
- Each face encoding is compared against the known faces using Euclidean distance.
- The face is labeled with the name of the closest match if the distance is below a threshold (default tolerance of 0.6 in `face_recognition`).
- The result image with bounding boxes and names is saved and displayed.

## Notes

- The first time you run the app, it may take a moment to load the known faces.
- For best results, use clear, frontal face images in the `known_faces` directory.
- The app does not persist data; known faces are reloaded each time the app starts.

## Troubleshooting

- If you encounter issues with `dlib` installation, ensure you have Visual Studio Build Tools installed (Windows) or the necessary build dependencies (Linux/Mac).
- Make sure the `known_faces` directory exists and contains valid image files.
- The app creates an `uploads` directory for temporary files.

## License

This project is for educational purposes only.
