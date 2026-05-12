from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory, jsonify
import os
import time
import face_recognition
import cv2
import numpy as np
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'supersecretkey'
app.config['UPLOAD_FOLDER'] = 'uploads/'
app.config['KNOWN_FACES_DIR'] = 'known_faces/'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB limit

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Load known faces and their encodings
known_face_encodings = []
known_face_names = []

def load_known_faces():
    global known_face_encodings, known_face_names
    known_face_encodings = []
    known_face_names = []
    for filename in os.listdir(app.config['KNOWN_FACES_DIR']):
        if filename.endswith(('.jpg', '.jpeg', '.png')):
            image_path = os.path.join(app.config['KNOWN_FACES_DIR'], filename)
            image = face_recognition.load_image_file(image_path)
            encodings = face_recognition.face_encodings(image)
            if encodings:
                known_face_encodings.append(encodings[0])
                known_face_names.append(os.path.splitext(filename)[0])

load_known_faces()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/recognize', methods=['POST'])
def recognize_image():
    if not request.content_type or not request.content_type.startswith('image/'):
        return jsonify({'error': 'Unsupported content type. Send raw image bytes with Content-Type: image/jpeg.'}), 400

    image_bytes = request.data
    if not image_bytes:
        return jsonify({'error': 'Empty request body'}), 400

    filename = f'esp32_{int(time.time())}.jpg'
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    with open(filepath, 'wb') as f:
        f.write(image_bytes)

    unknown_image = face_recognition.load_image_file(filepath)
    face_locations = face_recognition.face_locations(unknown_image)
    face_encodings = face_recognition.face_encodings(unknown_image, face_locations)

    unknown_image_bgr = cv2.cvtColor(unknown_image, cv2.COLOR_RGB2BGR)
    if not known_face_encodings and face_encodings:
        return jsonify({'error': 'No known faces are loaded. Add images to the known_faces directory for recognition.'}), 400

    face_names = []
    for face_encoding in face_encodings:
        name = 'Unknown'
        if known_face_encodings:
            matches = face_recognition.compare_faces(known_face_encodings, face_encoding)
            face_distances = face_recognition.face_distance(known_face_encodings, face_encoding)
            best_match_index = np.argmin(face_distances)
            if matches[best_match_index]:
                name = known_face_names[best_match_index]
        face_names.append(name)

    for (top, right, bottom, left), name in zip(face_locations, face_names):
        cv2.rectangle(unknown_image_bgr, (left, top), (right, bottom), (0, 0, 255), 2)
        cv2.rectangle(unknown_image_bgr, (left, bottom - 35), (right, bottom), (0, 0, 255), cv2.FILLED)
        font = cv2.FONT_HERSHEY_DUPLEX
        cv2.putText(unknown_image_bgr, name, (left + 6, bottom - 6), font, 1.0, (255, 255, 255), 1)

    result_filename = 'result_' + filename
    result_filepath = os.path.join(app.config['UPLOAD_FOLDER'], result_filename)
    cv2.imwrite(result_filepath, unknown_image_bgr)

    return jsonify({
        'result_image': url_for('uploaded_file', filename=result_filename, _external=True),
        'faces': len(face_names),
        'recognized': face_names,
    })

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        flash('No file part')
        return redirect(request.url)
    file = request.files['file']
    if file.filename == '':
        flash('No selected file')
        return redirect(request.url)
    if file:
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Process the image for face recognition
        unknown_image = face_recognition.load_image_file(filepath)
        face_locations = face_recognition.face_locations(unknown_image)
        face_encodings = face_recognition.face_encodings(unknown_image, face_locations)
        
        os.remove(filepath)  # Remove the original uploaded file to save space

        # Convert to BGR for OpenCV
        unknown_image_bgr = cv2.cvtColor(unknown_image, cv2.COLOR_RGB2BGR)
        
        if not known_face_encodings and face_encodings:
            flash('No known faces are loaded. Add images to the known_faces directory for recognition.', 'error')

        face_names = []
        for face_encoding in face_encodings:
            name = "Unknown"
            if known_face_encodings:
                matches = face_recognition.compare_faces(known_face_encodings, face_encoding)
                face_distances = face_recognition.face_distance(known_face_encodings, face_encoding)
                best_match_index = np.argmin(face_distances)
                if matches[best_match_index]:
                    name = known_face_names[best_match_index]
            face_names.append(name)
        
        # Draw boxes and labels on the image
        for (top, right, bottom, left), name in zip(face_locations, face_names):
            # Draw a box around the face
            cv2.rectangle(unknown_image_bgr, (left, top), (right, bottom), (0, 0, 255), 2)
            # Draw a label with a name below the face
            cv2.rectangle(unknown_image_bgr, (left, bottom - 35), (right, bottom), (0, 0, 255), cv2.FILLED)
            font = cv2.FONT_HERSHEY_DUPLEX
            cv2.putText(unknown_image_bgr, name, (left + 6, bottom - 6), font, 1.0, (255, 255, 255), 1)
        
        # Save the result image
        result_filename = 'result_' + filename
        result_filepath = os.path.join(app.config['UPLOAD_FOLDER'], result_filename)
        cv2.imwrite(result_filepath, unknown_image_bgr)
        
        # Clean up the original upload (optional)
        # os.remove(filepath)
        
        return redirect(url_for('show_result', filename=result_filename))
    
    return redirect(request.url)

@app.route('/result/<filename>')
def show_result(filename):
    return render_template('result.html', filename=filename)

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

if __name__ == '__main__':
    app.run(debug=True)