"""tremorz: minify-inspired Python obfuscator (POC)."""

__version__ = "0.1.0"

from .pipeline import obfuscate_source

__all__ = ["obfuscate_source", "__version__"]