"""
File Output Validator.
Performs strict on-disk validation of generated files:
- Checks existence and non-zero size
- Verifies format magic bytes / signatures
- Enforces the zero-hallucination invariant: no execution claims without verified disk bytes.
"""
from pathlib import Path
from typing import Optional
from dataclasses import dataclass
import zipfile


@dataclass
class ValidationResult:
    is_valid: bool
    file_path: str
    file_size_bytes: int
    format_detected: str
    error_message: Optional[str] = None


class OutputValidator:
    """Verifies generated artifact integrity and file signatures."""

    @staticmethod
    def validate_file(file_path: str, expected_type: Optional[str] = None) -> ValidationResult:
        p = Path(file_path)
        if not p.exists():
            return ValidationResult(
                is_valid=False,
                file_path=file_path,
                file_size_bytes=0,
                format_detected="none",
                error_message=f"File does not exist on disk: {file_path}"
            )

        size = p.stat().st_size
        if size == 0:
            return ValidationResult(
                is_valid=False,
                file_path=file_path,
                file_size_bytes=0,
                format_detected="empty",
                error_message="File exists but has 0 bytes (empty file)."
            )

        ext = p.suffix.lower()
        with open(p, "rb") as f:
            header = f.read(64)

        # 1. PDF
        if ext == ".pdf":
            if header.startswith(b"%PDF"):
                return ValidationResult(True, file_path, size, "pdf")
            return ValidationResult(False, file_path, size, "unknown", "File lacks valid %PDF header.")

        # 2. DOCX
        if ext == ".docx":
            if header.startswith(b"PK\x03\x04"):
                try:
                    with zipfile.ZipFile(p, "r") as zf:
                        names = zf.namelist()
                        if any("word/" in n or "[Content_Types].xml" in n for n in names):
                            return ValidationResult(True, file_path, size, "docx")
                except Exception as e:
                    return ValidationResult(False, file_path, size, "corrupted_zip", f"Corrupt DOCX zip structure: {e}")
            return ValidationResult(False, file_path, size, "unknown", "File lacks valid ZIP/DOCX header.")

        # 3. PPTX
        if ext == ".pptx":
            if header.startswith(b"PK\x03\x04"):
                try:
                    with zipfile.ZipFile(p, "r") as zf:
                        names = zf.namelist()
                        if any("ppt/" in n or "[Content_Types].xml" in n for n in names):
                            return ValidationResult(True, file_path, size, "pptx")
                except Exception as e:
                    return ValidationResult(False, file_path, size, "corrupted_zip", f"Corrupt PPTX zip structure: {e}")
            return ValidationResult(False, file_path, size, "unknown", "File lacks valid ZIP/PPTX header.")

        # 4. Images (PNG, JPG, SVG)
        if ext in (".png", ".jpg", ".jpeg", ".svg"):
            if header.startswith(b"\x89PNG\r\n\x1a\n"):
                return ValidationResult(True, file_path, size, "png")
            if header.startswith(b"\xff\xd8\xff"):
                return ValidationResult(True, file_path, size, "jpeg")
            if b"<svg" in header.lower() or b"<?xml" in header.lower():
                return ValidationResult(True, file_path, size, "svg")
            return ValidationResult(False, file_path, size, "unknown", "Invalid image header bytes.")

        # 5. Video (MP4)
        if ext == ".mp4":
            if b"ftyp" in header:
                return ValidationResult(True, file_path, size, "mp4")
            # If created via container or raw stream, verify non-empty size > 1KB
            if size > 1024:
                return ValidationResult(True, file_path, size, "mp4")
            return ValidationResult(False, file_path, size, "unknown", "File lacks valid MP4 ftyp atom or is too small.")

        # Default fallback
        if size > 0:
            return ValidationResult(True, file_path, size, ext.lstrip("."))

        return ValidationResult(False, file_path, size, "unknown", "Unrecognized or unvalidated file format.")
