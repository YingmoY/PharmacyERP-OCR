from __future__ import annotations

import cv2
import numpy as np


def preprocess_invoice_image(image_bytes: bytes) -> np.ndarray:
    """对发票图片进行视觉预处理，提升 OCR 识别稳定性。"""
    np_buffer = np.frombuffer(image_bytes, dtype=np.uint8)
    image = cv2.imdecode(np_buffer, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("无法解析图片，请确认上传文件是否为有效图片")

    # 1) 灰度化降低颜色干扰
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    # 2) 双边滤波在去噪同时尽量保留边缘
    denoised = cv2.bilateralFilter(gray, d=9, sigmaColor=75, sigmaSpace=75)
    # 3) 自适应阈值增强文本与背景对比
    binary = cv2.adaptiveThreshold(
        denoised,
        maxValue=255,
        adaptiveMethod=cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        thresholdType=cv2.THRESH_BINARY,
        blockSize=35,
        C=11,
    )

    return binary
