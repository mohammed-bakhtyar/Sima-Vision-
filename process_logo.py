import cv2
import numpy as np
from pathlib import Path

# Paths
input_path = r"C:\Users\hp\.gemini\antigravity\scratch\dollar-tracker\frontend\assets\logo.png"
output_path = r"C:\Users\hp\.gemini\antigravity\scratch\dollar-tracker\frontend\assets\logo_transparent.png"

# Read image
img = cv2.imread(input_path)
if img is None:
    print("Could not read image!")
    exit(1)

# Convert to HSV to better isolate the blue/cyan background
hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)

# The text is silver/gray/white. In HSV, white/gray has very low saturation.
s = hsv[:,:,1]
v = hsv[:,:,2]

# Text mask: Saturation < 80 AND Value > 120
text_mask = cv2.bitwise_and(
    cv2.threshold(s, 90, 255, cv2.THRESH_BINARY_INV)[1],  # Low saturation
    cv2.threshold(v, 100, 255, cv2.THRESH_BINARY)[1]      # High brightness
)

# Smooth the mask to keep antialiasing
text_mask = cv2.GaussianBlur(text_mask, (3,3), 0)

# Create an output image with an alpha channel
b, g, r = cv2.split(img)
alpha = text_mask

output = cv2.merge([b, g, r, alpha])

cv2.imwrite(output_path, output)
print(f"Successfully processed logo! Saved to {output_path}")
