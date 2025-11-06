# journey-genie

A comprehensive Python application that generates professional travel itineraries using Ollama, GPT-OSS, LLaVA, and Hugging Face models.

## Features

- 🤖 **AI-Powered Content Generation**: Uses specified GPT-OSS model via Ollama
- 📸 **Intelligent Photo Captions**: LLaVA model generates contextual captions
- 📝 **Personal Notes Integration**: Compiles your JSONL notes into insider tips
- 🏛️ **Cultural & Historical Insights**: AI generates engaging background content
- 📄 **Professional PDFs**: Beautiful, styled PDFs ready for your travel blog
- 🌐 **Web Interface**: Easy-to-use Flask web app
- 📱 **Responsive Design**: Works on desktop and mobile

## Tech Stack

- **Backend**: Python 3.8+
- **AI Models**: Ollama (GPT-OSS, LLaVA)
- **PDF Generation**: ReportLab
- **Web Framework**: Flask
- **Image Processing**: Pillow (PIL)

## Installation

### 1. Prerequisites

First, install and set up Ollama:

```bash
# Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Pull required models
ollama pull llama3.2  # or your preferred GPT-OSS model
ollama pull llava     # for image captioning

# Verify installation
ollama list
```

### 2. Python Environment

```bash
# Clone or download the project
git clone <your-repo-url>
cd travel-itinerary-generator

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Directory Setup

```bash
# Create necessary directories
python -c "from config import Config; Config.ensure_directories()"

# Or run the utility script
python utils.py
```

## Configuration

### Environment Variables

Create a `.env` file:

```env
OLLAMA_URL=http://localhost:11434
TEXT_MODEL=llama3.2
VISION_MODEL=llava
FLASK_SECRET_KEY=your-secret-key-here
```

### Model Configuration

Edit `config.py` to adjust model settings:

```python
class Config:
    # Model settings
    TEXT_MODEL = "llama3.2"  # Your GPT-OSS model
    VISION_MODEL = "llava"   # For image captioning
    TEMPERATURE = 0.7        # Creativity level
    MAX_TOKENS = 2000        # Response length
```

## Usage

### Option 1: Web Interface (Recommended)

```bash
# Start the Flask app
python app.py

# Open browser to http://localhost:5000
```

**Web Interface Steps:**
1. **Upload Files**: Upload your JSONL notes and photos (individual files or ZIP)
2. **Configure**: Set destination, duration, and content options
3. **Generate**: AI processes your content (2-5 minutes)
4. **Download**: Get your professionally styled PDF

### Option 2: Command Line

```bash
# Run the generator directly
python travel_itinerary_generator.py
```

## Data Format

### JSONL Notes Format

Each line in your JSONL file should be a JSON object:

```json
{
  "place": "Oia Village",
  "notes": "Famous for sunset views, blue-domed churches, and narrow cobblestone streets. Best sunset spot is near the castle ruins.",
  "category": "village",
  "coordinates": [36.4618, 25.3753],
  "insider_tips": [
    "Arrive 45 minutes early for sunset",
    "Visit early morning to avoid crowds"
  ]
}
```

**Required Fields:**
- `place`: Location name
- `notes`: Your detailed notes about the place

**Optional Fields:**
- `category`: Type of place (beach, museum, restaurant, etc.)
- `coordinates`: [latitude, longitude]
- `insider_tips`: Array of practical tips

### Photo Organization

**Directory Structure:**
```
photos/
├── Oia_Village/
│   ├── sunset_01.jpg
│   ├── blue_domes_02.jpg
│   └── narrow_streets_03.jpg
├── Red_Beach/
│   ├── red_cliffs_01.jpg
│   └── beach_view_02.jpg
└── Ancient_Akrotiri/
    ├── excavation_site_01.jpg
    └── frescoes_02.jpg
```

**Naming Tips:**
- Use descriptive filenames
- Separate words with underscores
- Include location in folder name
- Supported: JPG, JPEG, PNG

## Generated PDF Features

### Content Sections

1. **Title Page**: Destination and overview
2. **Cultural Insights**: Local customs, traditions, food culture
3. **Historical Context**: Key events and architectural significance
4. **Day-by-Day Itinerary**: Detailed schedule with timing
5. **Photo Integration**: Optimized images with AI-generated captions
6. **Insider Tips**: Your personal recommendations highlighted

### Design Elements

- **Professional Styling**: Clean, modern PDF layout
- **Color Scheme**: Consistent branding-ready design
- **Typography**: Readable fonts optimized for print/digital
- **Image Optimization**: Automatically resized and compressed
- **Responsive Layout**: Works well at different zoom levels

## Advanced Configuration

### Custom AI Prompts

Modify prompts in `travel_itinerary_generator.py`:

```python
# Custom system prompt for your writing style
system_prompt = """You are an expert travel writer specializing in sustainable tourism.
Focus on local culture, authentic experiences, and responsible travel.
Write in an engaging, informative tone that appeals to conscious travelers."""

# Customize content generation
cultural_prompt = f"""
Write engaging cultural insights about {destination} focusing on:
- Traditional crafts and local artisans
- Food culture and cooking methods
- Social customs and etiquette
- Seasonal festivals and celebrations
Make it practical for travelers who want authentic experiences.
"""
```

### PDF Styling Customization

Edit styles in `create_styled_pdf()` method:

```python
# Custom color scheme
title_color = colors.HexColor('#1E3A8A')  # Deep blue
accent_color = colors.HexColor('#F59E0B')  # Amber
text_color = colors.HexColor('#374151')   # Dark gray

# Custom fonts (if installed)
title_style.fontName = 'Helvetica-Bold'
body_style.fontName = 'Times-Roman'
```

### Model Fine-tuning

For specialized content, you can use different models:

```python
# Different models for different content types
CULTURAL_MODEL = "mistral:7b-instruct"  # Better for cultural content
HISTORICAL_MODEL = "llama3.1:8b"       # Better for historical facts
PRACTICAL_MODEL = "codellama:7b"       # Better for structured info
```

## Performance Optimization

### Batch Processing

For large photo collections:

```python
# Process images in batches
BATCH_SIZE = 5  # Adjust based on your system
async def process_photos_batch(photos, batch_size=5):
    for i in range(0, len(photos), batch_size):
        batch = photos[i:i + batch_size]
        # Process batch
        await asyncio.sleep(1)  # Rate limiting
```

### Caching

Enable caching for repeated generations:

```python
# Add to config.py
ENABLE_CACHING = True
CACHE_DIR = BASE_DIR / "cache"

# Cache generated captions and content
import hashlib
def get_cache_key(image_path, context):
    return hashlib.md5(f"{image_path}_{context}".encode()).hexdigest()
```

## Troubleshooting

### Common Issues

**1. Ollama Connection Failed**
```bash
# Check if Ollama is running
ollama list

# Start Ollama if needed
ollama serve

# Test connection
curl http://localhost:11434/api/tags
```

**2. Model Not Found**
```bash
# Pull the required model
ollama pull llama3.2
ollama pull llava

# List available models
ollama list
```

**3. Memory Issues with Large Photos**
```python
# Reduce image processing size in config.py
MAX_IMAGE_SIZE = (600, 400)  # Smaller size
BATCH_SIZE = 3               # Smaller batches
```

**4. PDF Generation Fails**
```bash
# Install required system packages
sudo apt-get install python3-dev
pip install --upgrade reportlab
```

**5. Slow Generation**
```python
# Optimize model settings
"options": {
    "temperature": 0.5,     # Lower for faster generation
    "num_predict": 1000,    # Limit response length
    "num_ctx": 2048         # Reduce context window
}
```

### Logging and Debugging

Enable detailed logging:

```python
# Add to your script
import logging
logging.basicConfig(level=logging.DEBUG)

# Check generation logs
tail -f itinerary_generator.log
```

## Deployment

### Local Server

```bash
# Production-ready server
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

### Docker Deployment

Create `Dockerfile`:

```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 5000

CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:app"]
```

Build and run:

```bash
docker build -t travel-itinerary-generator .
docker run -p 5000:5000 -v /path/to/ollama:/ollama travel-itinerary-generator
```
## Extending the System

### Adding New Content Types

```python
# Add restaurant recommendations
async def generate_restaurant_recommendations(self, destination, notes):
    restaurant_prompt = f"""
    Based on these travel notes about {destination}, recommend authentic restaurants:
    {notes}
    
    Focus on:
    - Local specialties and traditional dishes
    - Hidden gems locals love
    - Price ranges and dining etiquette
    - Reservation requirements
    """
    
    return await self.ollama.generate_text(
        self.text_model, restaurant_prompt, self.system_prompt
    )
```

### Custom PDF Sections

```python
# Add custom sections to PDF
def add_restaurant_section(self, story, restaurants):
    story.append(Paragraph("Where to Eat", self.subtitle_style))
    
    for restaurant in restaurants:
        story.append(Paragraph(f"📍 {restaurant['name']}", self.body_style))
        story.append(Paragraph(restaurant['description'], self.body_style))
        story.append(Spacer(1, 10))
```

## Support

- 📖 **Documentation**: Check this README and inline code comments
- 🐛 **Issues**: Report bugs via GitHub issues

## Roadmap

### Upcoming Features

- [ ] **Multi-language Support**: Generate itineraries in different languages
- [ ] **Template System**: Customizable PDF templates
- [ ] **Map Integration**: Embed interactive maps in PDFs
- [ ] **Social Sharing**: Direct sharing to social platforms
- [ ] **Collaborative Editing**: Multiple contributors per itinerary
- [ ] **Analytics**: Track popular destinations and content
- [ ] **Mobile App**: Native iOS/Android app
- [ ] **WordPress Plugin**: Direct integration with travel blogs

### Version History

- **v1.0.0**: Initial release with basic functionality
- **v1.1.0**: Added web interface and batch processing
- **v1.2.0**: Enhanced PDF styling and photo optimization
- **v1.3.0**: Added cultural insights and historical context
- **v2.0.0**: Complete rewrite with modular architecture

---

## Quick Start Example

Here's a complete example to get you started:

### 1. Prepare Your Data

Create `sample_notes.jsonl`:
```json
{"place": "Eiffel Tower", "notes": "Iconic iron lattice tower, best views from Trocadéro, avoid crowds by visiting early morning", "category": "landmark", "insider_tips": ["Book skip-the-line tickets", "Visit at sunset for golden hour photos"]}
{"place": "Louvre Museum", "notes": "World's largest art museum, home to Mona Lisa, plan at least 3 hours", "category": "museum", "insider_tips": ["Enter through less crowded Carrousel entrance", "Buy tickets online to avoid queues"]}
{"place": "Seine River Cruise", "notes": "Relaxing way to see Paris landmarks from water, evening cruises include dinner", "category": "activity", "insider_tips": ["Book sunset cruise for romantic atmosphere", "Sit on right side for better monument views"]}
```

### 2. Organize Photos
```
photos/
├── Eiffel_Tower/
│   ├── tower_day.jpg
│   └── tower_sunset.jpg
├── Louvre_Museum/
│   ├── entrance.jpg
│   └── mona_lisa_room.jpg
└── Seine_River/
    ├── cruise_boat.jpg
    └── river_view.jpg
```

### 3. Run the Generator

**Web Interface:**
```bash
python app.py
# Open http://localhost:5000
# Upload files and configure
```

**Command Line:**
```bash
python travel_itinerary_generator.py
```

### 4. Result

You'll get a professional PDF with:
- Beautiful title page for "Paris, France"
- Cultural insights about Parisian lifestyle
- Historical context about the city's development
- Day-by-day itinerary with your notes enhanced by AI
- Your photos with AI-generated captions
- Insider tips prominently displayed
- Professional formatting ready for your blog

The entire process takes 2-5 minutes depending on the number of photos and your system performance.

---

**Happy Travels! 🌍✈️**