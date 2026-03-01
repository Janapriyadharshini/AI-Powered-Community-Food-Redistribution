import os
import shutil

# Base paths
src_base = "datasets"
dst_base = os.path.join("datasets", "train")

# Create 'train' folder if it doesn't exist
if not os.path.exists(dst_base):
    os.makedirs(dst_base)

# Move 'fresh' folder
if os.path.exists(os.path.join(src_base, "fresh")):
    shutil.move(os.path.join(src_base, "fresh"), os.path.join(dst_base, "fresh"))

# Move and rename 'spoil' to 'spoiled'
if os.path.exists(os.path.join(src_base, "spoil")):
    shutil.move(os.path.join(src_base, "spoil"), os.path.join(dst_base, "spoiled"))

print("✅ Folders moved successfully.")
