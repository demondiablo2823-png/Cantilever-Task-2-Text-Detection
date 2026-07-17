import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

try:
    import pytesseract
except ImportError:
    pytesseract = None


@dataclass
class OCRResult:
    raw_text: str = ""
    cleaned_text: str = ""
    confidence: float | None = None
    engine: str = "tesseract"
    metadata: dict[str, Any] = field(default_factory=dict)
    error: str | None = None

    @property
    def success(self) -> bool:
        return self.error is None

    @property
    def display_text(self) -> str:
        return self.cleaned_text or self.raw_text


class OCRService:

    SUPPORTED_ENGINES: frozenset[str] = frozenset({"tesseract"})
    DEFAULT_CONFIG: str = "--psm 3 --oem 1"

    def __init__(
        self,
        tesseract_cmd: str = "tesseract",
        lang: str = "eng",
        config: str = "",
        preprocess: bool = True,
        grayscale: bool = True,
        denoise: bool = False,
        threshold: bool = True,
        deskew: bool = False,
        upscale: bool = True,
    ) -> None:
        self.tesseract_cmd = tesseract_cmd
        self.lang = lang
        self.config = config or self.DEFAULT_CONFIG
        self.preprocess = preprocess
        self.grayscale = grayscale
        self.denoise = denoise
        self.threshold = threshold
        self.deskew = deskew
        self.upscale = upscale
        logger.info(
            "OCRService initialised [cmd=%s, lang=%s, preprocess=%s]",
            tesseract_cmd, lang, preprocess,
        )

    def extract_text(self, image_path: Path) -> OCRResult:
        image_path = Path(image_path)
        logger.info("Starting OCR pipeline for: %s", image_path.name)

        if not image_path.exists():
            msg = f"Image file not found: {image_path}"
            logger.error(msg)
            return OCRResult(error=msg, engine="tesseract")

        if not image_path.is_file():
            msg = f"Path is not a file: {image_path}"
            logger.error(msg)
            return OCRResult(error=msg, engine="tesseract")

        self._configure_tesseract()

        ocr_path: Path = image_path
        preprocessed_path: Path | None = None

        if self.preprocess:
            try:
                from app.services.image_processing import ImageProcessor
                processor = ImageProcessor(
                    grayscale=self.grayscale,
                    denoise=self.denoise,
                    threshold=self.threshold,
                    deskew=self.deskew,
                    upscale=self.upscale,
                )
                result_path = processor.process(image_path)
                if result_path != image_path and result_path.exists():
                    preprocessed_path = result_path
                    ocr_path = result_path
                    logger.info("Using preprocessed image: %s", ocr_path.name)
            except Exception as exc:
                logger.warning(
                    "Preprocessing failed for '%s' — using original: %s",
                    image_path.name, exc,
                )

        try:
            raw_text = self._run_tesseract(ocr_path)
            confidence = self._get_confidence(ocr_path)
            cleaned = self._post_process(raw_text)

            logger.info(
                "OCR complete for '%s': %d chars, confidence=%.1f%%",
                image_path.name,
                len(cleaned),
                confidence if confidence is not None else 0.0,
            )

            return OCRResult(
                raw_text=raw_text,
                cleaned_text=cleaned,
                confidence=confidence,
                engine="tesseract",
                metadata={
                    "word_count": len(cleaned.split()),
                    "char_count": len(cleaned),
                    "lang": self.lang,
                    "config": self.config,
                    "filename": image_path.name,
                    "preprocessed": preprocessed_path is not None,
                },
            )

        except Exception as exc:
            return self._handle_error(exc, image_path)

        finally:
            if preprocessed_path is not None and preprocessed_path.exists():
                try:
                    preprocessed_path.unlink()
                    logger.debug("Deleted temp file: %s", preprocessed_path.name)
                except OSError as del_exc:
                    logger.warning(
                        "Could not delete temp file '%s': %s",
                        preprocessed_path, del_exc,
                    )

    def _configure_tesseract(self) -> None:
        if pytesseract is None:
            logger.error("pytesseract is not installed. Run: pip install pytesseract")
            raise ImportError("pytesseract is not installed.")
        pytesseract.pytesseract.tesseract_cmd = self.tesseract_cmd
        logger.debug("Tesseract cmd set to: %s", self.tesseract_cmd)

    def _run_tesseract(self, image_path: Path) -> str:
        from PIL import Image
        logger.debug(
            "Running image_to_string [lang=%s, config=%s]", self.lang, self.config
        )
        with Image.open(str(image_path)) as img:
            text: str = pytesseract.image_to_string(
                img,
                lang=self.lang,
                config=self.config,
            )
        logger.debug("image_to_string returned %d chars.", len(text))
        return text

    def _get_confidence(self, image_path: Path) -> float | None:
        try:
            from PIL import Image
            with Image.open(str(image_path)) as img:
                data = pytesseract.image_to_data(
                    img,
                    lang=self.lang,
                    config=self.config,
                    output_type=pytesseract.Output.DICT,
                )
            confidences = [
                int(c) for c in data.get("conf", [])
                if c != "" and int(c) >= 0
            ]
            if not confidences:
                return None
            mean_conf = sum(confidences) / len(confidences)
            logger.debug("Mean OCR confidence: %.1f%% (%d words)", mean_conf, len(confidences))
            return round(mean_conf, 1)
        except Exception as exc:
            logger.warning("Could not compute confidence score: %s", exc)
            return None

    def _post_process(self, raw_text: str) -> str:
        from app.utils.helpers import clean_ocr_text
        return clean_ocr_text(raw_text)

    def _handle_error(self, exc: Exception, image_path: Path) -> OCRResult:
        exc_name = type(exc).__name__

        if "TesseractNotFoundError" in exc_name or "tesseract" in str(exc).lower():
            msg = (
                "Tesseract OCR is not installed or not found on the system PATH. "
                "Install it with: sudo apt install tesseract-ocr"
            )
        elif "ImportError" in exc_name:
            msg = (
                "pytesseract Python package is not installed. "
                "Run: pip install pytesseract"
            )
        elif isinstance(exc, OSError):
            msg = f"Could not read the image file '{image_path.name}': {exc}"
        else:
            msg = f"OCR processing failed: {exc}"

        logger.error(
            "OCR failed for '%s' [%s]: %s",
            image_path.name, exc_name, exc, exc_info=True,
        )
        return OCRResult(error=msg, engine="tesseract")


def extract_text(
    image_path: Path,
    tesseract_cmd: str = "tesseract",
    lang: str = "eng",
    config: str = "",
) -> OCRResult:
    service = OCRService(tesseract_cmd=tesseract_cmd, lang=lang, config=config)
    return service.extract_text(image_path)
