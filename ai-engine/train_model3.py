import os
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.utils import class_weight
from tensorflow.keras.utils import to_categorical
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout, Bidirectional, Masking
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint, ReduceLROnPlateau
from tensorflow.keras.regularizers import l2

print("Booting up the Advanced Training Pipeline (V3)...")

# --- 1. SETUP & CONFIG ---
DATA_PATH = "keypoints_dataset"
SEQUENCE_LENGTH = 30
FEATURES = 258 

try:
    my_words = np.load('classes.npy')
    label_map = {label.upper(): num for num, label in enumerate(my_words)}
    print(f"Loaded {len(my_words)} words from dictionary.")
except FileNotFoundError:
    print("CRITICAL ERROR: classes.npy not found.")
    exit()

# --- 2. LOAD AND PAD DATA ---
print("Loading .npy arrays into RAM...")
sequences, labels = [], []

for word in os.listdir(DATA_PATH):
    word_path = os.path.join(DATA_PATH, word)
    if not os.path.isdir(word_path) or word not in label_map:
        continue
        
    for sequence_file in os.listdir(word_path):
        res = np.load(os.path.join(word_path, sequence_file))
        
        if len(res) > SEQUENCE_LENGTH:
            start = (len(res) - SEQUENCE_LENGTH) // 2
            res = res[start:start + SEQUENCE_LENGTH]
        elif len(res) < SEQUENCE_LENGTH:
            padding = np.zeros((SEQUENCE_LENGTH - len(res), FEATURES))
            res = np.vstack((res, padding))
            
        sequences.append(res)
        labels.append(label_map[word])

X = np.array(sequences)
y = to_categorical(labels, num_classes=len(my_words))

print(f"Original Dataset loaded! Shape of X: {X.shape}")

# --- 3. SPLIT & BALANCE THE DATA ---
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.15, random_state=42)

y_integers = np.argmax(y_train, axis=1)
unique_classes = np.unique(y_integers)

weights = class_weight.compute_class_weight(
    class_weight='balanced',
    classes=unique_classes,
    y=y_integers
)

class_weights_dict = {i: 1.0 for i in range(len(my_words))}
for cls, weight in zip(unique_classes, weights):
    class_weights_dict[cls] = weight

# --- 4. DATA AUGMENTATION (THE CURE FOR OVERFITTING) ---
print("Applying Mathematical Data Augmentation...")

def augment_keypoints(X_data):
    # 1. Add subtle random noise (simulating shaky cameras or slightly different body shapes)
    noise = np.random.normal(0, 0.015, X_data.shape)
    
    # 2. Add random scaling (simulating people standing closer or further from the webcam)
    scales = np.random.uniform(0.85, 1.15, size=(X_data.shape[0], 1, 1))
    
    return (X_data * scales) + noise

# Clone the training data, augment it, and add it to our existing pool
X_train_aug = augment_keypoints(X_train)
X_train = np.concatenate((X_train, X_train_aug))
y_train = np.concatenate((y_train, y_train))

print(f"Augmentation Complete! New Training Shape: {X_train.shape}")

# --- 5. BUILD THE ADVANCED BiLSTM ARCHITECTURE ---
print("Constructing the Optimized BiLSTM Neural Network...")
model = Sequential()

model.add(Masking(mask_value=0.0, input_shape=(SEQUENCE_LENGTH, FEATURES)))

# Shrunk the brain to prevent memorization, added L2 Regularization, and increased Dropout
model.add(Bidirectional(LSTM(128, return_sequences=True, activation='tanh', kernel_regularizer=l2(0.001))))
model.add(Dropout(0.4))
model.add(Bidirectional(LSTM(64, return_sequences=False, activation='tanh', kernel_regularizer=l2(0.001))))
model.add(Dropout(0.4))

model.add(Dense(128, activation='relu', kernel_regularizer=l2(0.001)))
model.add(Dropout(0.2))
model.add(Dense(len(my_words), activation='softmax'))

model.compile(optimizer='Adam', loss='categorical_crossentropy', metrics=['categorical_accuracy'])

# --- 6. SMART TRAINING CALLBACKS ---
callbacks = [
    # Stops if it doesn't improve for 20 epochs
    EarlyStopping(monitor='val_categorical_accuracy', patience=20, restore_best_weights=True),
    # Saves the absolute best version
    ModelCheckpoint('perfect_action.h5', monitor='val_categorical_accuracy', save_best_only=True, mode='max'),
    # Automatically slows down the learning rate if the AI gets stuck
    ReduceLROnPlateau(monitor='val_categorical_accuracy', factor=0.5, patience=7, min_lr=0.00001, verbose=1)
]

print("Starting training! Let the machine learn...")
history = model.fit(
    X_train, y_train,
    validation_data=(X_test, y_test),
    epochs=200,
    batch_size=32,
    callbacks=callbacks,
    class_weight=class_weights_dict
)

print("========================================")
print("TRAINING COMPLETE!")
print("Your highly optimized brain is saved as: perfect_action.h5")
print("========================================")