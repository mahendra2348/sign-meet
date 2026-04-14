import cv2
import numpy as np
import mediapipe as mp
from tensorflow.keras.models import load_model
from collections import deque
import base64
from flask import Flask
from flask_socketio import SocketIO, emit
 
# --- 1. SETUP ---
app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*")

print("Loading 104-Word BiLSTM Brain...")
actions = np.load('classes.npy')
model = load_model('perfect_action.h5')
print(f"Brain Loaded! Ready for Meeting with {len(actions)} words.")

mp_holistic = mp.solutions.holistic
holistic = mp_holistic.Holistic(min_detection_confidence=0.5, min_tracking_confidence=0.5)

# We only need the frame buffer now. The prediction buffer is gone!
frame_buffer = deque(maxlen=30)        
sentence = []
CONFIDENCE_THRESHOLD = 0.40  # Lowered so the AI isn't afraid to guess

is_processing = False

def extract_keypoints(results):
    if results.pose_landmarks:
        pose = np.array([[res.x, res.y, res.z, res.visibility] for res in results.pose_landmarks.landmark]).flatten()
    else:
        pose = np.zeros(132)
        
    if results.left_hand_landmarks:
        lh = np.array([[res.x, res.y, res.z] for res in results.left_hand_landmarks.landmark]).flatten()
    else:
        lh = np.zeros(63)
        
    if results.right_hand_landmarks:
        rh = np.array([[res.x, res.y, res.z] for res in results.right_hand_landmarks.landmark]).flatten()
    else:
        rh = np.zeros(63)
        
    return np.concatenate([pose, lh, rh])

def is_actively_signing(frame_buffer):
    left_wrist_x = [frame[60] for frame in frame_buffer]
    left_wrist_y = [frame[61] for frame in frame_buffer]
    right_wrist_x = [frame[64] for frame in frame_buffer]
    right_wrist_y = [frame[65] for frame in frame_buffer]

    left_movement = (max(left_wrist_x) - min(left_wrist_x)) + (max(left_wrist_y) - min(left_wrist_y))
    right_movement = (max(right_wrist_x) - min(right_wrist_x)) + (max(right_wrist_y) - min(right_wrist_y))
    
    # Lowered resting threshold to 1% movement to ensure we don't accidentally block subtle signs
    if left_movement < 0.01 and right_movement < 0.01:
        return False
    return True

# --- 3. THE WEBSOCKET RECEIVER ---
@socketio.on('video_frame')
def handle_frame(data):
    global sentence, is_processing
    
    if is_processing: return 
    is_processing = True 
    
    try:
        if ',' not in data: return 
            
        encoded_data = data.split(',')[1]
        nparr = np.frombuffer(base64.b64decode(encoded_data), np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if frame is None: return 

        image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image.flags.writeable = False
        results = holistic.process(image)

        hands_visible = bool(results.left_hand_landmarks or results.right_hand_landmarks)

        if hands_visible:
            keypoints = extract_keypoints(results)
            frame_buffer.append(keypoints)

            # When we have exactly 2 seconds of video (30 frames)
            if len(frame_buffer) == 30:
                if not is_actively_signing(frame_buffer):
                    # Fast-forward the buffer slightly so we don't predict resting hands
                    for _ in range(10): frame_buffer.popleft()
                else:
                    sequence_30 = np.array(frame_buffer)
                    res = model.predict(np.expand_dims(sequence_30, axis=0), verbose=0)[0]
                    best_guess = np.argmax(res)
                    confidence = res[best_guess]
                    current_word = actions[best_guess]
                    
                    # Print every single guess to the terminal so you can see its thought process
                    print(f"Guess: {current_word} ({confidence:.2f})")
                    
                    if confidence > CONFIDENCE_THRESHOLD:
                        if len(sentence) == 0 or current_word != sentence[-1]:
                            sentence.append(current_word)
                            print(f">>> LOCKED IN: {current_word} <<<")
                            emit('ai_subtitle', {'text': current_word.upper()})
                        
                        # THE MAGIC FIX: Unconditionally wipe the memory. 
                        # This gives the server a 2-second cooldown to gather the next gesture.
                        frame_buffer.clear()
                    else:
                        # If the AI isn't confident, dump the oldest 5 frames so we don't predict on every single frame and lag the server
                        for _ in range(5): frame_buffer.popleft()
        else:
            # If you drop your hands, wipe the memory immediately so old gestures don't get mixed with new ones
            if len(frame_buffer) > 0:
                frame_buffer.clear()

        if len(sentence) > 5:
            sentence = sentence[-5:]
        
    except Exception as e:
        print(f"Backend Error: {e}")
    finally:
        is_processing = False

if __name__ == '__main__':
    print("Starting AI WebSocket Server on port 5000...")
    socketio.run(app, host='0.0.0.0', port=5000)