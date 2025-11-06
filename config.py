import os
from pathlib import Path

class Config:
    # Ollama settings
    OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
    TEXT_MODEL = os.getenv("TEXT_MODEL", "gpt-oss:20b")  # or your GPT-OSS model
    VISION_MODEL = os.getenv("VISION_MODEL", "llava")
    
    # File paths
    BASE_DIR = Path(__file__).parent
    DATA_DIR = BASE_DIR / "data"
    PHOTOS_DIR = BASE_DIR / "photos"
    OUTPUT_DIR = BASE_DIR / "output"
    TEMP_DIR = BASE_DIR / "temp"
    
    # PDF settings
    PDF_PAGE_SIZE = "A4"  # or "letter"
    PDF_MARGINS = 72  # points
    MAX_IMAGE_SIZE = (800, 600)  # pixels
    IMAGES_PER_DAY = 2
    
    # AI generation settings
    TEMPERATURE = 0.7
    TOP_P = 0.9
    MAX_TOKENS = 2000
    
    @classmethod
    def ensure_directories(cls):
        """Create necessary directories"""
        for dir_path in [cls.DATA_DIR, cls.PHOTOS_DIR, cls.OUTPUT_DIR, cls.TEMP_DIR]:
            dir_path.mkdir(exist_ok=True)