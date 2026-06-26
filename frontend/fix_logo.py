import cv2
import numpy as np

input_path = r"C:\Users\hp\.gemini\antigravity\scratch\dollar-tracker\frontend\assets\logo.png"
output_path = r"C:\Users\hp\.gemini\antigravity\scratch\dollar-tracker\frontend\assets\logo_transparent.png"

img = cv2.imread(input_path, cv2.IMREAD_UNCHANGED)
if img is None:
    print("Error loading image")
    exit(1)

if len(img.shape) == 3 and img.shape[2] == 4:
    bgr = img[:, :, :3]
else:
    bgr = img

# Grayscale for thresholding
gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)

# The silver text is bright. Background is dark blue.
# Extract anything brighter than 120 (mid-gray).
_, mask = cv2.threshold(gray, 120, 255, cv2.THRESH_BINARY)

# Smooth the edges of the text
mask = cv2.GaussianBlur(mask, (3, 3), 0)
_, mask = cv2.threshold(mask, 128, 255, cv2.THRESH_BINARY)

b, g, r = cv2.split(bgr)
output = cv2.merge([b, g, r, mask])

cv2.imwrite(output_path, output)
print("Successfully generated logo_transparent.png")
