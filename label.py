from tensorflow.keras.preprocessing.image import ImageDataGenerator

train_dir = 'datasets/train'

datagen = ImageDataGenerator(rescale=1./255, validation_split=0.2)

train_data = datagen.flow_from_directory(
    train_dir,
    target_size=(150, 150),
    batch_size=16,
    class_mode='binary',
    subset='training'
)

print("Class indices:", train_data.class_indices)
