"""
인테리어 사진 AI 보정 (OpenCV + Pillow)

S3와 무관한 순수 이미지 처리 함수들.
"""

import math
import numpy as np

try:
    import cv2
except ImportError:
    cv2 = None

from PIL import Image, ImageEnhance


def _ensure_cv2():
    if cv2 is None:
        raise ImportError("opencv-python-headless가 설치되지 않았습니다")


def auto_brightness(image: np.ndarray) -> tuple[np.ndarray, dict]:
    """CLAHE 기반 자동 밝기/대비 보정

    인테리어 사진은 실내 조명으로 어두운 경우가 많으므로
    적응형 히스토그램 균등화를 적용합니다.
    """
    _ensure_cv2()

    # LAB 색공간으로 변환 (밝기 채널만 보정)
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    l_channel, a, b = cv2.split(lab)

    # 보정 전 평균 밝기
    before_mean = float(np.mean(l_channel))

    # CLAHE 적용
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    l_corrected = clahe.apply(l_channel)

    after_mean = float(np.mean(l_corrected))

    # 병합
    lab_corrected = cv2.merge([l_corrected, a, b])
    result = cv2.cvtColor(lab_corrected, cv2.COLOR_LAB2BGR)

    return result, {
        "brightness_before": round(before_mean, 1),
        "brightness_after": round(after_mean, 1),
        "brightness_delta": round(after_mean - before_mean, 1),
    }


def auto_level(image: np.ndarray) -> tuple[np.ndarray, dict]:
    """수평 보정 (Hough Line Transform)

    벽, 바닥, 천장의 직선을 감지하여 기울기를 보정합니다.
    """
    _ensure_cv2()

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150, apertureSize=3)

    # 직선 감지
    lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=100, minLineLength=100, maxLineGap=10)

    if lines is None or len(lines) == 0:
        return image, {"angle": 0.0, "lines_detected": 0}

    # 수평/수직에 가까운 직선의 각도 수집
    angles = []
    for line in lines:
        x1, y1, x2, y2 = line[0]
        angle = math.degrees(math.atan2(y2 - y1, x2 - x1))
        # 수평선 후보 (-15도 ~ 15도)
        if -15 < angle < 15:
            angles.append(angle)

    if not angles:
        return image, {"angle": 0.0, "lines_detected": len(lines)}

    # 중앙값 각도로 회전
    median_angle = float(np.median(angles))

    # 미세 기울기만 보정 (5도 이내)
    if abs(median_angle) < 0.3 or abs(median_angle) > 5.0:
        return image, {"angle": 0.0, "lines_detected": len(lines)}

    h, w = image.shape[:2]
    center = (w // 2, h // 2)
    rotation_matrix = cv2.getRotationMatrix2D(center, median_angle, 1.0)
    result = cv2.warpAffine(image, rotation_matrix, (w, h), borderMode=cv2.BORDER_REPLICATE)

    return result, {
        "angle": round(median_angle, 2),
        "lines_detected": len(lines),
    }


def auto_white_balance(image: np.ndarray) -> tuple[np.ndarray, dict]:
    """Gray World 화이트밸런스 보정

    형광등/LED 등 실내 조명의 색온도 차이를 보정합니다.
    """
    _ensure_cv2()

    result = image.copy().astype(np.float64)
    avg_b = np.mean(result[:, :, 0])
    avg_g = np.mean(result[:, :, 1])
    avg_r = np.mean(result[:, :, 2])
    avg_gray = (avg_b + avg_g + avg_r) / 3

    if avg_b == 0 or avg_g == 0 or avg_r == 0:
        return image, {"wb_correction": [1.0, 1.0, 1.0]}

    result[:, :, 0] = np.clip(result[:, :, 0] * (avg_gray / avg_b), 0, 255)
    result[:, :, 1] = np.clip(result[:, :, 1] * (avg_gray / avg_g), 0, 255)
    result[:, :, 2] = np.clip(result[:, :, 2] * (avg_gray / avg_r), 0, 255)

    return result.astype(np.uint8), {
        "wb_correction": [
            round(avg_gray / avg_b, 3),
            round(avg_gray / avg_g, 3),
            round(avg_gray / avg_r, 3),
        ]
    }


def enhance_photo(input_path: str, output_path: str) -> dict:
    """통합 사진 보정

    밝기/대비 → 수평 보정 → 화이트밸런스 순서로 적용.

    Args:
        input_path: 입력 이미지 경로
        output_path: 출력 이미지 경로

    Returns:
        각 보정 단계의 파라미터를 포함한 딕셔너리
    """
    _ensure_cv2()

    image = cv2.imread(input_path)
    if image is None:
        raise ValueError(f"이미지를 읽을 수 없습니다: {input_path}")

    params = {}

    # 1. 밝기/대비 보정
    image, brightness_params = auto_brightness(image)
    params["brightness"] = brightness_params

    # 2. 수평 보정
    image, level_params = auto_level(image)
    params["level"] = level_params

    # 3. 화이트밸런스
    image, wb_params = auto_white_balance(image)
    params["white_balance"] = wb_params

    # 저장 (JPEG 품질 95)
    cv2.imwrite(output_path, image, [cv2.IMWRITE_JPEG_QUALITY, 95])

    return params


def create_thumbnail(input_path: str, output_path: str, size: tuple[int, int] = (400, 300)) -> None:
    """썸네일 생성

    비율 유지하면서 지정 크기에 맞게 리사이즈.
    """
    with Image.open(input_path) as img:
        img.thumbnail(size, Image.LANCZOS)
        img.save(output_path, "JPEG", quality=85)
