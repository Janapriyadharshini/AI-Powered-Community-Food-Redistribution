"""
augment_and_train_1000.py

Place this file in your project root. Make sure:
 - datasets/train/fresh contains your fresh images
 - datasets/train/spoiled contains your spoiled images

Run:
  python augment_and_train_1000.py
"""
import os
import shutil
import json
import numpy as np
from glob import glob
from tensorflow.keras.preprocessing.image import ImageDataGenerator, load_img, img_to_array
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.models import Sequential, load_model
from tensorflow.keras.layers import GlobalAveragePooling2D, Dense, Dropout
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping, ReduceLROnPlateau
from sklearn.utils import class_weight
from sklearn.metrics import classification_report, confusion_matrix
import matplotlib.pyplot as plt

# -------- CONFIG ----------
ORIG_TRAIN_DIR = 'datasets/train'             # must contain 'fresh' and 'spoiled' subfolders
AUG_DIR = 'datasets/augmented_train'          # script will create this
TARGET_PER_CLASS = 1000                       # target images per class
IMG_SIZE = (224, 224)
BATCH = 32
EPOCHS_PHASE1 = 10     # frozen-base training
EPOCHS_FINE = 5        # fine-tuning
SEED = 42
# --------------------------

SUPPORTED_EXT = ('.jpg', '.jpeg', '.png', '.bmp')

def find_image_files(folder):
    return [f for f in os.listdir(folder) if f.lower().endswith(SUPPORTED_EXT)]

def copy_originals(src_class_dir, dst_class_dir):
    os.makedirs(dst_class_dir, exist_ok=True)
    copied = 0
    for fname in find_image_files(src_class_dir):
        src = os.path.join(src_class_dir, fname)
        dst = os.path.join(dst_class_dir, fname)
        if not os.path.exists(dst):
            shutil.copy2(src, dst)
            copied += 1
    return copied

def augment_class(src_class_dir, dst_class_dir, target_count, img_size=IMG_SIZE):
    # Copy originals (if not already copied)
    copied = copy_originals(src_class_dir, dst_class_dir)
    print(f"Copied {copied} originals from {src_class_dir} -> {dst_class_dir}")

    existing = find_image_files(dst_class_dir)
    if len(existing) == 0:
        raise RuntimeError(f"No images found in {src_class_dir} — cannot augment.")

    current = len(existing)
    print(f"Current images in {dst_class_dir}: {current}. Target: {target_count}")

    # Augmenter (keeps image size same as load_img(target_size=...))
    datagen = ImageDataGenerator(
        rotation_range=30,
        width_shift_range=0.18,
        height_shift_range=0.18,
        shear_range=0.12,
        zoom_range=0.18,
        horizontal_flip=True,
        fill_mode='nearest'
    )

    originals = existing[:]  # names of originals copied into dst (we will reuse them)
    idx = 0
    while current < target_count:
        fname = originals[idx % len(originals)]
        path = os.path.join(dst_class_dir, fname)
        try:
            img = load_img(path, target_size=img_size)
        except Exception as e:
            print("Skipping corrupt/unreadable image:", path, e)
            idx += 1
            continue
        x = img_to_array(img)
        x = x.reshape((1,)+x.shape)  # (1,h,w,3)
        prefix = f"aug_{idx}"
        gen = datagen.flow(x, batch_size=1, save_to_dir=dst_class_dir, save_prefix=prefix, save_format='jpg')
        next(gen)  # save one augmented image
        current += 1
        idx += 1
        if idx % 100 == 0:
            print(f"... augmented {current}/{target_count}")
    print(f"Finished augmentation for {dst_class_dir}. Final count: {current}")

# 1) Make augmented dataset with at least TARGET_PER_CLASS images per class
if not os.path.exists(ORIG_TRAIN_DIR):
    raise RuntimeError(f"Original train folder not found: {ORIG_TRAIN_DIR}")

classes = [d for d in os.listdir(ORIG_TRAIN_DIR) if os.path.isdir(os.path.join(ORIG_TRAIN_DIR, d))]
if not classes:
    raise RuntimeError(f"No class subfolders found in {ORIG_TRAIN_DIR}. Expected 'fresh' and 'spoiled' subfolders.")

print("Detected classes:", classes)

# create AUG_DIR and augment each class
for cls in classes:
    src = os.path.join(ORIG_TRAIN_DIR, cls)
    dst = os.path.join(AUG_DIR, cls)
    augment_class(src, dst, TARGET_PER_CLASS, img_size=IMG_SIZE)

# 2) Generators for training + validation
train_datagen = ImageDataGenerator(
    rescale=1./255,
    rotation_range=20,
    width_shift_range=0.12,
    height_shift_range=0.12,
    zoom_range=0.12,
    horizontal_flip=True,
    validation_split=0.2
)

val_datagen = ImageDataGenerator(rescale=1./255, validation_split=0.2)

train_gen = train_datagen.flow_from_directory(
    AUG_DIR,
    target_size=IMG_SIZE,
    batch_size=BATCH,
    class_mode='binary',
    subset='training',
    shuffle=True,
    seed=SEED
)

val_gen = val_datagen.flow_from_directory(
    AUG_DIR,
    target_size=IMG_SIZE,
    batch_size=BATCH,
    class_mode='binary',
    subset='validation',
    shuffle=False,
    seed=SEED
)

print("Class indices:", train_gen.class_indices)
print("Train samples:", train_gen.samples, "Val samples:", val_gen.samples)

# 3) Class weights in case of imbalance (should be balanced after augmentation but safe)
classes_unique = np.unique(train_gen.classes)
cw = class_weight.compute_class_weight('balanced', classes=classes_unique, y=train_gen.classes)
class_weights = {int(c): float(w) for c,w in zip(classes_unique, cw)}
print("Class weights:", class_weights)

# 4) Build model (MobileNetV2 base)
base = MobileNetV2(weights='imagenet', include_top=False, input_shape=(IMG_SIZE[0], IMG_SIZE[1], 3))
base.trainable = False

model = Sequential([
    base,
    GlobalAveragePooling2D(),
    Dense(256, activation='relu'),
    Dropout(0.5),
    Dense(1, activation='sigmoid')
])

model.compile(optimizer=Adam(1e-4), loss='binary_crossentropy', metrics=['accuracy'])
model.summary()

# 5) Callbacks
checkpoint = ModelCheckpoint('best_spoilage_model.h5', monitor='val_accuracy', save_best_only=True, verbose=1)
es = EarlyStopping(monitor='val_accuracy', patience=6, restore_best_weights=True, verbose=1)
rlr = ReduceLROnPlateau(monitor='val_loss', factor=0.5, patience=3, verbose=1)

# 6) Train phase 1 (frozen base)
history = model.fit(
    train_gen,
    validation_data=val_gen,
    epochs=EPOCHS_PHASE1,
    class_weight=class_weights,
    callbacks=[checkpoint, es, rlr]
)

# 7) Evaluate on validation and show confusion matrix + report
val_preds = model.predict(val_gen, verbose=1)
val_pred_labels = (val_preds > 0.5).astype(int).reshape(-1)
val_true = val_gen.classes

idx_to_name = {v:k for k,v in train_gen.class_indices.items()}
target_names = [idx_to_name[i] for i in sorted(idx_to_name.keys())]

print("\nConfusion matrix:")
print(confusion_matrix(val_true, val_pred_labels))

print("\nClassification report:")
print(classification_report(val_true, val_pred_labels, target_names=target_names))

# Save class indices for prediction helper
with open('class_indices.json', 'w') as f:
    json.dump(train_gen.class_indices, f)
print("Saved class_indices.json")

# Plot accuracy curves
plt.figure(figsize=(8,4))
plt.plot(history.history.get('accuracy',[]), label='train_acc')
plt.plot(history.history.get('val_accuracy',[]), label='val_acc')
plt.title("Phase1: Train vs Val accuracy")
plt.legend()
plt.show()

# 8) Fine-tune: unfreeze last layers of base
print("Starting fine-tuning: unfreezing last 30 layers of base model")
base.trainable = True
for layer in base.layers[:-30]:
    layer.trainable = False

model.compile(optimizer=Adam(1e-5), loss='binary_crossentropy', metrics=['accuracy'])

history_ft = model.fit(
    train_gen,
    validation_data=val_gen,
    epochs=EPOCHS_FINE,
    class_weight=class_weights,
    callbacks=[checkpoint, es, rlr]
)

# Final evaluation
val_preds = model.predict(val_gen, verbose=1)
val_pred_labels = (val_preds > 0.5).astype(int).reshape(-1)
print("\nConfusion matrix after fine-tune:")
print(confusion_matrix(val_true, val_pred_labels))
print("\nClassification report after fine-tune:")
print(classification_report(val_true, val_pred_labels, target_names=target_names))

model.save('spoilage_model_final.h5')
print("Saved final model to spoilage_model_final.h5")

# Plot fine-tune curves
plt.figure(figsize=(8,4))
plt.plot(history_ft.history.get('accuracy',[]), label='ft_train_acc')
plt.plot(history_ft.history.get('val_accuracy',[]), label='ft_val_acc')
plt.title("Fine-tune: Train vs Val accuracy")
plt.legend()
plt.show()


# 9) Prediction helper
def predict_image(path, model_path='spoilage_model_final.h5'):
    if not os.path.exists(model_path):
        raise RuntimeError(f"Model file not found: {model_path}")
    m = load_model(model_path)
    with open('class_indices.json', 'r') as f:
        class_indices = json.load(f)
    idx_to_name = {int(v):k for k,v in class_indices.items()}
    img = load_img(path, target_size=IMG_SIZE)
    arr = img_to_array(img)/255.0
    arr = np.expand_dims(arr, 0)
    p = float(m.predict(arr)[0][0])
    label_idx = int(p > 0.5)
    label_name = idx_to_name[label_idx]
    print(f"Image: {path}  prob={p:.4f}  -> predicted: {label_name}")
    return p, label_name

# Example usage:
# predict_image("datasets/augmented_train/spoiled/aug_0_0.jpg")
