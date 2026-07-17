import logging
import time
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

ImageArray = Any


class ProcessingStep:
    def __init__(self, name: str) -> None:
        self.name = name

    def __enter__(self):
        self.start = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        elapsed = (time.perf_counter() - self.start) * 1000
        if exc_type is None:
            logger.debug("Step '%s' completed in %.1f ms", self.name, elapsed)
        else:
            logger.error("Step '%s' failed after %.1f ms: %s", self.name, elapsed, exc_val)


class ImageProcessor:
    def __init__(
        self,
        grayscale: bool = True,
        denoise: bool = False,
        threshold: bool = True,
        deskew: bool = False,
        upscale: bool = True,
        clahe: bool = True,
        pad: bool = True,
        min_dpi_width: int = 1000,
    ) -> None:
        self.grayscale = grayscale
        self.denoise = denoise
        self.threshold = threshold
        self.deskew = deskew
        self.upscale = upscale
        self.clahe = clahe
        self.pad = pad
        self.min_dpi_width = min_dpi_width

    def process(self, image_path: Path) -> Path:
        if not image_path.exists():
            raise FileNotFoundError(f"Image not found: {image_path}")

        try:
            import cv2
        except ImportError:
            logger.warning(
                "OpenCV (cv2) is not installed — skipping preprocessing. "
                "Install with: pip install opencv-python-headless"
            )
            return image_path

        with ProcessingStep("full_pipeline"):
            logger.info("Starting preprocessing pipeline for: %s", image_path.name)

            img = self._load_image(image_path)

            if self.upscale:
                img = self._upscale(img)

            if self.grayscale:
                img = self._to_grayscale(img)

            if self.clahe:
                img = self._apply_clahe(img)

            if self.denoise:
                img = self._denoise(img)

            if self.threshold:
                img = self._threshold(img)

            if self.deskew:
                img = self._deskew(img)

            if self.pad:
                img = self._smart_pad(img)

            preprocessed_path = self._save_temp(img, image_path)

        logger.info(
            "Preprocessing complete: %s → %s",
            image_path.name, preprocessed_path.name,
        )
        return preprocessed_path

    def _load_image(self, path: Path) -> ImageArray:
        with ProcessingStep("load_image"):
            import cv2
            img = cv2.imread(str(path), cv2.IMREAD_COLOR)
            if img is None:
                raise ValueError(
                    f"OpenCV could not decode image: '{path.name}'. "
                    "The file may be corrupted or in an unsupported format."
                )
            h, w = img.shape[:2]
            logger.debug("Loaded image: %s [%dx%d px]", path.name, w, h)
            return img

    def _upscale(self, img: ImageArray) -> ImageArray:
        with ProcessingStep("upscale"):
            import cv2
            h, w = img.shape[:2]
            if w >= self.min_dpi_width:
                return img
            scale: float = self.min_dpi_width / w
            new_w = int(w * scale)
            new_h = int(h * scale)
            upscaled = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_LANCZOS4)
            logger.debug(
                "Upscaled: %dx%d → %dx%d (scale=%.2fx)", w, h, new_w, new_h, scale
            )
            return upscaled

    def _to_grayscale(self, img: ImageArray) -> ImageArray:
        with ProcessingStep("grayscale"):
            import cv2
            if len(img.shape) == 2:
                return img
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            logger.debug("Converted to grayscale.")
            return gray

    def _apply_clahe(self, img: ImageArray) -> ImageArray:
        with ProcessingStep("clahe"):
            import cv2
            if len(img.shape) == 3 and img.shape[2] == 3:
                lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
                l, a, b = cv2.split(lab)
                clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
                l_clahe = clahe.apply(l)
                lab_clahe = cv2.merge([l_clahe, a, b])
                result = cv2.cvtColor(lab_clahe, cv2.COLOR_LAB2BGR)
            else:
                clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
                result = clahe.apply(img)
            logger.debug("Applied CLAHE contrast enhancement.")
            return result

    def _denoise(self, img: ImageArray) -> ImageArray:
        with ProcessingStep("denoise"):
            import cv2
            if len(img.shape) == 3 and img.shape[2] == 3:
                denoised = cv2.fastNlMeansDenoisingColored(
                    img, h=10, hColor=10, templateWindowSize=7, searchWindowSize=21
                )
            else:
                denoised = cv2.fastNlMeansDenoising(
                    img, h=10, templateWindowSize=7, searchWindowSize=21
                )
            logger.debug("Applied NL-Means denoising.")
            return denoised

    def _threshold(self, img: ImageArray) -> ImageArray:
        with ProcessingStep("threshold"):
            import cv2
            if len(img.shape) == 3:
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            else:
                gray = img
            _otsu_val, binary = cv2.threshold(
                gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU,
            )
            logger.debug("Applied Otsu threshold (val=%.1f).", _otsu_val)
            return binary

    def _deskew(self, img: ImageArray) -> ImageArray:
        with ProcessingStep("deskew"):
            import cv2
            import numpy as np
            if len(img.shape) == 3:
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            else:
                _, binary = cv2.threshold(img, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if not contours:
                logger.debug("Deskew: no contours found — skipping.")
                return img
            largest = max(contours, key=cv2.contourArea)
            rect = cv2.minAreaRect(largest)
            angle = rect[-1]
            if angle < -45:
                angle += 90.0
            elif angle > 45:
                angle -= 90.0
            if abs(angle) < 0.5:
                logger.debug("Deskew: angle %.2f° < 0.5° — skipping.", angle)
                return img
            h, w = img.shape[:2]
            centre = (w // 2, h // 2)
            rotation_matrix = cv2.getRotationMatrix2D(centre, angle, scale=1.0)
            deskewed = cv2.warpAffine(
                img, rotation_matrix, (w, h),
                flags=cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_REPLICATE,
            )
            logger.debug("Deskewed by %.2f degrees.", angle)
            return deskewed

    def _smart_pad(self, img: ImageArray) -> ImageArray:
        with ProcessingStep("smart_pad"):
            import cv2
            import numpy as np
            h, w = img.shape[:2]
            pad_x = max(int(w * 0.05), 20)
            pad_y = max(int(h * 0.05), 20)
            padded = cv2.copyMakeBorder(
                img,
                top=pad_y,
                bottom=pad_y,
                left=pad_x,
                right=pad_x,
                borderType=cv2.BORDER_CONSTANT,
                value=255,
            )
            logger.debug(
                "Padded image: %dx%d → %dx%d (+x=%d, +y=%d)",
                w, h, w + 2 * pad_x, h + 2 * pad_y, pad_x, pad_y,
            )
            return padded

    def _save_temp(self, img: ImageArray, source_path: Path) -> Path:
        with ProcessingStep("save_temp"):
            import cv2
            temp_path: Path = source_path.parent / f"_pre_{source_path.name}"
            success: bool = cv2.imwrite(str(temp_path), img, [cv2.IMWRITE_JPEG_QUALITY, 95])
            if not success:
                raise OSError(f"cv2.imwrite failed — could not write temp file: {temp_path}")
            size_kb = temp_path.stat().st_size // 1024
            logger.debug("Preprocessed image saved: %s (%d KB)", temp_path.name, size_kb)
            return temp_path
