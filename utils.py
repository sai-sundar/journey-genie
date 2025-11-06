import json
import asyncio
from pathlib import Path
from typing import List, Dict, Any
import logging

def setup_logging():
    """Setup logging configuration"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('itinerary_generator.log'),
            logging.StreamHandler()
        ]
    )
    return logging.getLogger(__name__)

def validate_jsonl_format(jsonl_file: str) -> bool:
    """Validate JSONL file format"""
    try:
        with open(jsonl_file, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                if line.strip():
                    json.loads(line.strip())
        return True
    except (json.JSONDecodeError, FileNotFoundError) as e:
        print(f"JSONL validation error at line {line_num}: {e}")
        return False

def extract_place_keywords(text: str) -> List[str]:
    """Extract potential place names from text"""
    # Simple keyword extraction - can be enhanced with NLP
    import re
    
    # Common place indicators
    place_patterns = [
        r'\b[A-Z][a-z]+ (?:Beach|Park|Museum|Castle|Church|Temple|Market|Square)\b',
        r'\b(?:Mount|Mt\.?)\s+[A-Z][a-z]+\b',
        r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+(?:Village|Town|City|Island)\b'
    ]
    
    places = []
    for pattern in place_patterns:
        matches = re.findall(pattern, text)
        places.extend(matches)
    
    return list(set(places))

def optimize_image_for_pdf(image_path: str, max_size: tuple = (800, 600), 
                          quality: int = 85) -> str:
    """Optimize image for PDF inclusion"""
    from PIL import Image
    import tempfile
    
    with Image.open(image_path) as img:
        # Convert to RGB if necessary
        if img.mode in ('RGBA', 'LA', 'P'):
            img = img.convert('RGB')
        
        # Resize maintaining aspect ratio
        img.thumbnail(max_size, Image.Resampling.LANCZOS)
        
        # Save optimized image
        temp_file = tempfile.NamedTemporaryFile(
            suffix='.jpg', 
            delete=False, 
            dir='temp'
        )
        img.save(temp_file.name, 'JPEG', quality=quality, optimize=True)
        
        return temp_file.name

def create_photo_index(photo_directory: str) -> Dict[str, List[str]]:
    """Create an index of photos by location"""
    photo_dir = Path(photo_directory)
    index = {}
    
    for photo_path in photo_dir.rglob("*.{jpg,jpeg,png,JPG,JPEG,PNG}"):
        # Extract location from folder structure or filename
        location = photo_path.parent.name
        if location.lower() in ['photos', 'images', 'pics']:
            location = photo_path.stem
        
        location = location.replace('_', ' ').replace('-', ' ').title()
        
        if location not in index:
            index[location] = []
        index[location].append(str(photo_path))
    
    return index

async def batch_process_images(photos: List[str], process_func, batch_size: int = 5):
    """Process images in batches to avoid overwhelming the system"""
    results = []
    
    for i in range(0, len(photos), batch_size):
        batch = photos[i:i + batch_size]
        batch_tasks = [process_func(photo) for photo in batch]
        batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)
        results.extend(batch_results)
        
        # Small delay between batches
        await asyncio.sleep(1)
    
    return results

def create_sample_data_structure():
    """Create sample directory structure and files"""
    from config import Config
    
    Config.ensure_directories()
    
    # Create sample JSONL
    sample_places = [
        {
            "place": "Oia Village",
            "notes": "Iconic Santorini village famous for stunning sunsets, traditional Cycladic architecture with white-washed buildings and blue domes. The sunset viewing point near the castle ruins offers the best views but gets extremely crowded.",
            "category": "village",
            "coordinates": (36.4618, 25.3753),
            "insider_tips": [
                "Arrive 45 minutes before sunset to secure a good spot",
                "Visit early morning (7-9 AM) for photos without crowds",
                "Skip the expensive sunset restaurants - street viewing is just as good"
            ]
        },
        {
            "place": "Red Beach (Kokkini Paralia)",
            "notes": "Unique volcanic beach with dramatic red and black cliffs created by iron-rich volcanic rock. The contrast between the red cliffs, black sand, and blue sea is spectacular for photography.",
            "category": "beach",
            "coordinates": (36.3486, 25.3973),
            "insider_tips": [
                "Wear water shoes - the entry is rocky and can be sharp",
                "Best photography light is in late afternoon (4-6 PM)",
                "Bring your own umbrella - limited shade available"
            ]
        },
        {
            "place": "Ancient Akrotiri",
            "notes": "Remarkably preserved Minoan Bronze Age settlement from 1600 BC, often called the 'Greek Pompeii'. The site features incredible frescoes, advanced drainage systems, and multi-story buildings that showcase sophisticated ancient urban planning.",
            "category": "archaeological",
            "coordinates": (36.3567, 25.4013),
            "insider_tips": [
                "Visit early morning when it's cooler - site has limited shade",
                "Audio guide is essential for understanding the significance",
                "Allow 2-3 hours for a thorough visit"
            ]
        },
        {
            "place": "Santo Wines Winery",
            "notes": "Premier winery with panoramic caldera views and indigenous grape varieties like Assyrtiko. The volcanic soil creates unique mineral flavors in the wines. Sunset tastings are popular but book in advance.",
            "category": "winery",
            "coordinates": (36.3848, 25.4316),
            "insider_tips": [
                "Book sunset tasting sessions weeks in advance during peak season",
                "Try the Assyrtiko wine - it's unique to Santorini",
                "Designated driver or taxi recommended - no public transport back"
            ]
        },
        {
            "place": "Fira Town",
            "notes": "Capital of Santorini with stunning caldera views, museums, shopping, and dining. The cable car connects to the old port below. Mix of traditional and modern architecture with narrow marble-paved streets.",
            "category": "town",
            "coordinates": (36.4167, 25.4300),
            "insider_tips": [
                "Walk the caldera edge path from Fira to Oia (3 hours)",
                "Visit the Archaeological Museum for context before seeing ruins",
                "Evening dining has the best atmosphere and views"
            ]
        }
    ]
    
    jsonl_path = Config.DATA_DIR / "places_notes.jsonl"
    with open(jsonl_path, 'w', encoding='utf-8') as f:
        for place in sample_places:
            f.write(json.dumps(place, ensure_ascii=False) + '\n')
    
    print(f"Sample JSONL created: {jsonl_path}")
    
    # Create README for photos directory
    readme_path = Config.PHOTOS_DIR / "README.md"
    with open(readme_path, 'w') as f:
        f.write("""# Photos Directory Structure
                
Organize your photos using this structure for best results:

```
photos/
├── Oia_Village/
│   ├── sunset_01.jpg
│   ├── blue_domes_02.jpg
│   └── narrow_streets_03.jpg
├── Red_Beach/
│   ├── red_cliffs_01.jpg
│   └── beach_view_02.jpg
├── Ancient_Akrotiri/
│   ├── excavation_site_01.jpg
│   └── frescoes_02.jpg
└── Santo_Wines/
    ├── vineyard_view_01.jpg
    └── sunset_tasting_02.jpg
```

## Naming Conventions:
- Use descriptive filenames
- Separate words with underscores
- Include location in folder name
- Supported formats: JPG, JPEG, PNG

## Tips:
- Higher resolution images work better for captions
- Landscape orientation preferred for travel photos
- Include variety: wide shots, details, people, food
""")
    
    print(f"Photo directory README created: {readme_path}")

if __name__ == "__main__":
    create_sample_data_structure()