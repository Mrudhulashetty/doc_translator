"""Shared data classes."""
from dataclasses import dataclass, field


@dataclass
class Paragraph:
    text: str
    style: str = "normal"  # "normal" | "heading"


@dataclass
class ParaResult:
    original: str
    translated: str
    style: str = "normal"
    failed: bool = False
    error: str = ""
    flags: list = field(default_factory=list)


@dataclass
class JobResult:
    src: str
    tgt: str
    engine: str
    paragraphs: list
    segments: int = 0
    memory_hits: int = 0
    failures: int = 0
    words: int = 0
    quality: float = 0.0
