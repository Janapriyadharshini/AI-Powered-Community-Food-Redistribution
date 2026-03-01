import tensorflow as tf
from tensorflow.keras.preprocessing import image
import numpy as np

# Load the trained model once when the file is imported
model = tf.keras.models.load_model('spoilage_model.h5')

def predict_spoilage(img_path):
    try:
        # Preprocess the image
        img = image.load_img(img_path, target_size=(150, 150))
        img_array = image.img_to_array(img) / 255.0
        img_array = np.expand_dims(img_array, axis=0)

        # Make prediction
        prediction = model.predict(img_array)[0][0]

        # Interpret result
        if prediction >= 0.5:
            return {"label": "Spoiled", "confidence": float(prediction)}
        else:
            return {"label": "Fresh", "confidence": float(1 - prediction)}

    except Exception as e:
        return {"error": str(e)}
