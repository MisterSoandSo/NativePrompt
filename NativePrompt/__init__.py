import logging
import sys
from typing import Any, TYPE_CHECKING

__version__ = "1.0.0"

__all__ = ["NativePrompt", "__version__"]

logger = logging.getLogger(__name__)

if TYPE_CHECKING:
    from .base import Notify as NativePrompt


def __getattr__(name: str) -> Any:
    """Lazy-load module attributes on first access."""
    if name == "NativePrompt":
        if sys.platform == "win32":
            logger.debug("Initializing Windows notifier")
            from .WindowsPrompt import WinNotify as NativePrompt
        elif sys.platform == "darwin":
            logger.debug("Initializing macOS notifier")
            from .MacPrompt import MacNotify as NativePrompt
        elif sys.platform.startswith("linux"):
            logger.debug("Initializing Linux notifier")
            from .LinuxPrompt import UnixNotify as NativePrompt
        else:
            raise NotImplementedError(f"Unsupported OS: {sys.platform}")

        # Cache the imported class in global scope so subsequent calls don't re-import
        globals()["NativePrompt"] = NativePrompt
        return NativePrompt

    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> list[str]:
    """Ensure tab-completion and dir() work properly for lazy attributes."""
    return sorted(__all__)