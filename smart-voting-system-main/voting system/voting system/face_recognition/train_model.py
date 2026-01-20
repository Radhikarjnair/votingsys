import os
import numpy as np
from tensorflow.keras.preprocessing.image import load_img, img_to_array
from tensorflow.keras.utils import to_categorical
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Conv2D, MaxPooling2D, Flatten, Dense
from sklearn.preprocessing import LabelEncoder
import joblib

data_dir = '../assets/face_data/'
labels = []
images = []

for user in os.listdir(data_dir):
    user_path = os.path.join(data_dir, user)
    for img_name in os.listdir(user_path):
        img_path = os.path.join(user_path, img_name)
        img = load_img(img_path, target_size=(200, 200))
        img_array = img_to_array(img) / 255.0
        images.append(img_array)
        labels.append(user)

le = LabelEncoder()
labels_encoded = le.fit_transform(labels)

X = np.array(images)
y = to_categorical(labels_encoded)

model = Sequential([
    Conv2D(32, (3,3), activation='relu', input_shape=(200,200,3)),
    MaxPooling2D(2,2),
    Conv2D(64, (3,3), activation='relu'),
    MaxPooling2D(2,2),
    Flatten(),
    Dense(128, activation='relu'),
    Dense(len(le.classes_), activation='softmax')
])

model.compile(optimizer='adam', loss='categorical_crossentropy', metrics=['accuracy'])
model.fit(X, y, epochs=10)

model.save('../assets/face_model.h5')
joblib.dump(le, '../assets/label_encoder.pkl')

print("Model training complete!")
