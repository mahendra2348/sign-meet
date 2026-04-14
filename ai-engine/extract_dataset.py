import os
import shutil
import pandas as pd
import numpy as np
import re

print("Starting ASL Citizen Data Extractor...")

# --- 1. SET YOUR PATHS ---
# Read the massive dataset from the external folder
BASE_DIR = r"D:\asl_citizen"
SPLITS_DIR = os.path.join(BASE_DIR, "splits")
VIDEOS_DIR = os.path.join(BASE_DIR, "videos")

# Save the small, filtered dataset directly into your AI engine folder
OUTPUT_DIR = r"D:\sign-meet\ai-engine\filtered_dataset"

# --- 2. LOAD YOUR 104 WORDS ---
try:
    print("Loading your 104 words from classes.npy...")
    my_words = np.load('classes.npy')
    # Make sure everything is uppercase to match the CSV perfectly
    my_words = [word.upper() for word in my_words]
    print(f"Successfully loaded {len(my_words)} words to search for.")
except FileNotFoundError:
    print("CRITICAL ERROR: Could not find 'classes.npy'. Please make sure it is in this folder.")
    exit()

# Create the master output directory
if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)

# Create a sub-folder for every single word in your dictionary
for word in my_words:
    os.makedirs(os.path.join(OUTPUT_DIR, word), exist_ok=True)

# --- 3. FILTER AND COPY VIDEOS ---
csv_files = ["train.csv", "val.csv", "test.csv"]
total_copied = 0
not_found_count = 0

for csv_file in csv_files:
    csv_path = os.path.join(SPLITS_DIR, csv_file)
    
    if not os.path.exists(csv_path):
        print(f"Warning: Could not find {csv_path}")
        continue
        
    print(f"\nScanning {csv_file}...")
    df = pd.read_csv(csv_path)
    
    for index, row in df.iterrows():
        video_filename = row['Video file']
        raw_gloss = str(row['Gloss']).upper()
        
        # THE FIX: Strip trailing numbers. (e.g., "CRY1" becomes "CRY")
        clean_gloss = re.sub(r'\d+$', '', raw_gloss)
        
        # If the word is in your dictionary, grab it!
        if clean_gloss in my_words:
            src_path = os.path.join(VIDEOS_DIR, video_filename)
            dest_path = os.path.join(OUTPUT_DIR, clean_gloss, video_filename)
            
            # Check if the video exists in the massive folder
            if os.path.exists(src_path):
                # Only copy if we haven't already (prevents duplicate work if you restart the script)
                if not os.path.exists(dest_path):
                    shutil.copy2(src_path, dest_path)
                    total_copied += 1
                    
                    # Print progress every 100 videos so you know it hasn't crashed
                    if total_copied % 100 == 0:
                        print(f"Successfully copied {total_copied} videos so far...")
            else:
                not_found_count += 1

print("\n" + "="*50)
print(f"EXTRACTION COMPLETE!")
print(f"Total videos successfully copied: {total_copied}")
if not_found_count > 0:
    print(f"Warning: {not_found_count} videos were in the CSV but missing from the videos folder.")
print("="*50)