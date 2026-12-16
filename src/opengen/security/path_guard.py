"""
Path traversal and file safety guard.
"""
import os
from pathlib import Path
from typing import Optional, Union
from opengen.config import settings
from opengen.domain.errors import SecurityViolationError


class PathGuard:
    """Enforces strict filesystem boundary containment."""

    @staticmethod
    def validate_path(
        user_path: Union[str, Path],
        allowed_root: Optional[Union[str, Path]] = None,
    ) -> Path:
        """
        Resolves path and asserts it stays within allowed_root (defaults to BASE_DIR),
        preventing directory traversal ('../') and symlink escapes.
        """
        p = Path(user_path).resolve()
        root = Path(allowed_root or settings.BASE_DIR).resolve()

        if not p.is_relative_to(root):
            raise SecurityViolationError(
                f"Path traversal blocked: '{user_path}' resolves outside '{root}'."
            )

        if p.is_symlink():
            target = p.readlink().resolve()
            if not target.is_relative_to(root):
                raise SecurityViolationError("Symlink escape attempt blocked.")
        return p

    @staticmethod
    def assert_safe_path(user_path: str, allow_absolute: bool = True) -> Path:
        """Backward-compatible wrapper validating paths against settings.BASE_DIR."""
        return PathGuard.validate_path(user_path, allowed_root=settings.BASE_DIR)

    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """Removes dangerous characters and path traversal attempts from upload filenames."""
        basename = os.path.basename(filename)
        import re
        sanitized = re.sub(r'[^a-zA-Z0-9_.-]', '_', basename)
        return sanitized or "unnamed_file"
