from __future__ import annotations

import cv2
import numpy as np


def _decode_image(image_bytes: bytes) -> np.ndarray:
    """将字节流解码为 OpenCV BGR 图像。"""
    np_buffer = np.frombuffer(image_bytes, dtype=np.uint8)
    image = cv2.imdecode(np_buffer, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("无法解析图片，请确认上传文件是否为有效图片")
    return image


def _upscale_if_small(image: np.ndarray, min_short_edge: int = 1000) -> np.ndarray:
    """若图片短边低于阈值则等比放大，避免小图 OCR 识别率低。"""
    h, w = image.shape[:2]
    short_edge = min(h, w)
    if short_edge < min_short_edge:
        scale = min_short_edge / short_edge
        image = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    return image


def _deskew(gray: np.ndarray) -> np.ndarray:
    """基于最小面积矩形估计文本倾斜角并做仿射矫正。"""
    # 二值化后检测轮廓，拟合旋转角度
    thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
    coords = np.column_stack(np.where(thresh > 0))
    if coords.shape[0] < 50:
        return gray
    angle = cv2.minAreaRect(coords)[-1]
    # minAreaRect 返回角度范围 [-90, 0)，矫正映射到 [-45, 45]
    if angle < -45:
        angle = 90 + angle
    if abs(angle) < 0.3:
        return gray
    h, w = gray.shape
    center = (w // 2, h // 2)
    rotation_matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
    rotated = cv2.warpAffine(
        gray, rotation_matrix, (w, h),
        flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE,
    )
    return rotated


def _enhance_contrast(gray: np.ndarray) -> np.ndarray:
    """使用 CLAHE 自适应直方图均衡化增强局部对比度。"""
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    return clahe.apply(gray)


def _remove_stamp_color(image: np.ndarray) -> np.ndarray:
    """移除发票上的红色印章干扰，将红色区域置白。"""
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    # 红色在 HSV 中分布在两个区间
    lower_red1, upper_red1 = np.array([0, 70, 50]), np.array([10, 255, 255])
    lower_red2, upper_red2 = np.array([170, 70, 50]), np.array([180, 255, 255])
    mask = cv2.inRange(hsv, lower_red1, upper_red1) | cv2.inRange(hsv, lower_red2, upper_red2)
    image[mask > 0] = (255, 255, 255)
    return image


def preprocess_invoice_image(image_bytes: bytes) -> np.ndarray:
    """对发票图片进行多阶段视觉预处理，提升 OCR 识别稳定性。

    流程：解码 → 放大 → 去印章 → 灰度 → 矫正 → CLAHE → 去噪 → 二值化 → 形态学。
    """
    image = _decode_image(image_bytes)
    # 1) 小图等比放大
    image = _upscale_if_small(image)
    # 2) 去除红色印章干扰
    image = _remove_stamp_color(image)
    # 3) 灰度化
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    # 4) 倾斜矫正
    gray = _deskew(gray)
    # 5) CLAHE 增强对比度
    gray = _enhance_contrast(gray)
    # 6) 双边滤波降噪同时保留边缘
    denoised = cv2.bilateralFilter(gray, d=9, sigmaColor=75, sigmaSpace=75)
    # 7) 自适应阈值二值化
    binary = cv2.adaptiveThreshold(
        denoised,
        maxValue=255,
        adaptiveMethod=cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        thresholdType=cv2.THRESH_BINARY,
        blockSize=35,
        C=11,
    )
    # 8) 形态学闭操作修复断裂笔画
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
    binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
    return binary
