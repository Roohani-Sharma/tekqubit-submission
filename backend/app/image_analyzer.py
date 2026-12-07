from pathlib import Path
from typing import Dict, List
import cv2
import numpy as np

LOW_BRIGHTNESS_THRESHOLD = 85.0
BLUR_LAPLACIAN_THRESHOLD = 95.0


def analyze_image_file(file_path: Path) -> Dict:
    """Analyze a vehicle photograph using OpenCV for brightness, blur, and dimensions."""
    img = cv2.imread(str(file_path))
    if img is None:
        return {
            "brightness": 0.0,
            "blur_score": 0.0,
            "width": 0,
            "height": 0,
            "is_low_brightness": True,
            "is_blurry": True,
        }

    height, width = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    brightness = float(np.mean(gray))
    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    return {
        "brightness": round(brightness, 2),
        "blur_score": round(blur_score, 2),
        "width": int(width),
        "height": int(height),
        "is_low_brightness": brightness < LOW_BRIGHTNESS_THRESHOLD,
        "is_blurry": blur_score < BLUR_LAPLACIAN_THRESHOLD,
    }


def summarize_vehicle_images(image_metrics: List[Dict]) -> Dict:
    """Aggregate OpenCV quality metrics across all photographs for a vehicle."""
    if not image_metrics:
        return {
            "photo_count": 0,
            "avg_brightness": 0.0,
            "avg_blur_score": 0.0,
            "blurry_photo_count": 0,
            "low_brightness_count": 0,
        }

    count = len(image_metrics)
    avg_brightness = sum(m["brightness"] for m in image_metrics) / count
    avg_blur_score = sum(m["blur_score"] for m in image_metrics) / count
    blurry_count = sum(1 for m in image_metrics if m["is_blurry"])
    dark_count = sum(1 for m in image_metrics if m["is_low_brightness"])

    return {
        "photo_count": count,
        "avg_brightness": round(avg_brightness, 2),
        "avg_blur_score": round(avg_blur_score, 2),
        "blurry_photo_count": blurry_count,
        "low_brightness_count": dark_count,
    }
