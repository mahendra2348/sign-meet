import os
import cv2
import numpy as np
import mediapipe as mp

print("Starting MediaPipe Keypoint Extractor...")

# --- PATHS ---
INPUT_DIR = "filtered_dataset"
OUTPUT_DIR = "keypoints_dataset"

# --- MEDIAPIPE SETUP ---
mp_holistic = mp.solutions.holistic

# The exact same extraction logic from your server
def extract_keypoints(results):
    # Pose: 33 landmarks * 4 (x, y, z, visibility) = 132
    if results.pose_landmarks:
        pose = np.array([[res.x, res.y, res.z, res.visibility] for res in results.pose_landmarks.landmark]).flatten()
    else:
        pose = np.zeros(132)
        
    # Left Hand: 21 landmarks * 3 (x, y, z) = 63
    if results.left_hand_landmarks:
        lh = np.array([[res.x, res.y, res.z] for res in results.left_hand_landmarks.landmark]).flatten()
    else:
        lh = np.zeros(63)
        
    # Right Hand: 21 landmarks * 3 (x, y, z) = 63
    if results.right_hand_landmarks:
        rh = np.array([[res.x, res.y, res.z] for res in results.right_hand_landmarks.landmark]).flatten()
    else:
        rh = np.zeros(63)
        
    # Total: 132 + 63 + 63 = 258 features
    return np.concatenate([pose, lh, rh])

# Create master output folder
os.makedirs(OUTPUT_DIR, exist_ok=True)

words = os.listdir(INPUT_DIR)
total_videos = 0
processed_videos = 0

with mp_holistic.Holistic(min_detection_confidence=0.5, min_tracking_confidence=0.5) as holistic:
    for word in words:
        word_in_path = os.path.join(INPUT_DIR, word)
        word_out_path = os.path.join(OUTPUT_DIR, word)
        
        if not os.path.isdir(word_in_path):
            continue
            
        os.makedirs(word_out_path, exist_ok=True)
        videos = os.listdir(word_in_path)
        
        for video_name in videos:
            total_videos += 1
            video_path = os.path.join(word_in_path, video_name)
            
            # Create the new filename (.npy instead of .mp4)
            save_name = video_name.replace(".mp4", ".npy")
            save_path = os.path.join(word_out_path, save_name)
            
            # --- CHECKPOINTING: Skip if already processed ---
            if os.path.exists(save_path):
                processed_videos += 1
                continue
                
            # Process the video
            cap = cv2.VideoCapture(video_path)
            frames_data = []
            
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Convert color for MediaPipe
                image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                image.flags.writeable = False
                
                # Make prediction
                results = holistic.process(image)
                
                # Extract the 258 math features
                keypoints = extract_keypoints(results)
                frames_data.append(keypoints)
                
            cap.release()
            
            # Save the math arrays to the hard drive
            if len(frames_data) > 0:
                np.save(save_path, np.array(frames_data))
                processed_videos += 1
                
            if processed_videos % 50 == 0:
                print(f"Processed {processed_videos} / {total_videos} videos...")

print("========================================")
print(f"COMPLETE! Successfully extracted keypoints for {processed_videos} videos.")
print("========================================")