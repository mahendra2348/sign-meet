import cv2
import os
import time

print("Booting up the Noise Recording Studio...")

# --- Configuration ---
OUTPUT_DIR = os.path.join("filtered_dataset", "NONE")
RECORD_SECONDS = 2.5
FPS = 30 # Standard webcam framerate

# Create the directory if it doesn't exist
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Find the next available file number so we don't accidentally overwrite old files
existing_files = os.listdir(OUTPUT_DIR)
file_count = len([f for f in existing_files if f.endswith('.mp4')])
video_id = file_count + 1

print(f"Directory ready: {OUTPUT_DIR}")
print("=========================================")
print("CONTROLS:")
print("Press 'r' to RECORD a 2.5-second clip.")
print("Press 'q' to QUIT.")
print("=========================================")

cap = cv2.VideoCapture(0)

# Get camera resolution
width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
fourcc = cv2.VideoWriter_fourcc(*'mp4v') # Codec for .mp4

while True:
    ret, frame = cap.read()
    if not ret:
        print("CRITICAL ERROR: Failed to grab frame from camera. Is another app using it?")
        break
        
    # Draw instructions directly on the live video feed
    cv2.putText(frame, f"Saved Clips: {video_id - 1}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
    cv2.putText(frame, "Press 'r' to Record | 'q' to Quit", (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

    cv2.imshow("Noise Data Recorder", frame)
    
    key = cv2.waitKey(1) & 0xFF
    
    # Quit the app
    if key == ord('q'):
        print("Shutting down recorder...")
        break
        
    # Record a clip
    elif key == ord('r'):
        filename = os.path.join(OUTPUT_DIR, f"none_{video_id}.mp4")
        out = cv2.VideoWriter(filename, fourcc, FPS, (width, height))
        
        print(f"Recording {filename}...")
        
        # Start a timer and record for exactly 2.5 seconds
        start_time = time.time()
        while (time.time() - start_time) < RECORD_SECONDS:
            ret, rec_frame = cap.read()
            if ret:
                out.write(rec_frame)
                
                # Add a red "RECORDING" indicator to the screen
                cv2.circle(rec_frame, (width - 40, 40), 10, (0, 0, 255), -1)
                cv2.putText(rec_frame, "RECORDING", (width - 150, 45), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
                cv2.imshow("Noise Data Recorder", rec_frame)
                cv2.waitKey(1)
        
        out.release()
        print(f"Successfully Saved: {filename}")
        video_id += 1 # Update the counter for the next video

# Clean up
cap.release()
cv2.destroyAllWindows()