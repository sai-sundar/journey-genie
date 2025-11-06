# Journey Genie

**An AI-powered travel itinerary generator that transforms your travel notes and photos into professional PDF itineraries.**

Journey Genie uses local AI models (Ollama with GPT-OSS and LLaVA) to generate cultural insights, historical context, and image captions, then compiles everything into beautifully formatted PDFs perfect for travel blogs or personal keepsakes.

---

## Table of Contents

- [Features](#features)
- [Quick Start](#quick-start)
- [Installation](#installation)
- [Usage](#usage)
- [Data Format](#data-format)
- [Configuration](#configuration)
- [PDF Output](#pdf-output)
- [Advanced Topics](#advanced-topics)
- [Troubleshooting](#troubleshooting)

---

## Features

- **AI-Powered Content Generation** - Uses Ollama models (GPT-OSS) to generate engaging travel content
- **Intelligent Photo Captions** - LLaVA model creates contextual captions for your photos
- **Personal Notes Integration** - Compiles your JSONL notes into structured itineraries
- **Cultural & Historical Insights** - AI generates background information about destinations
- **Professional PDFs** - Beautiful, styled PDFs ready for publishing
- **Web Interface** - Easy-to-use Flask web app
- **Batch Processing** - Handle multiple photos efficiently

---

## Quick Start

### Prerequisites
```bash
# Install and setup Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Pull required models
ollama pull llama3.2
ollama pull llava
```

### Installation
```bash
# Clone the repository
git clone https://github.com/yourusername/journey-genie.git
cd journey-genie

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create required directories
python -c "from config import Config; Config.ensure_directories()"
```

### Run the Web App
```bash
python app.py
# Open http://localhost:5000 in your browser
```

**That's it!** Upload your notes and photos through the web interface, configure your preferences, and generate your PDF.

---

## Installation

### System Requirements
- Python 3.8 or higher
- Ollama installed and running
- 4GB+ RAM (8GB+ recommended for larger photo collections)

### Step 1: Install Ollama

Ollama provides the AI models for content generation:

```bash
# Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Pull the models you need
ollama pull llama3.2  # Text generation (or use mistral, llama3.1, etc.)
ollama pull llava     # Image captioning

# Verify installation
ollama list
```

### Step 2: Setup Python Environment

```bash
# Clone the repository
git clone https://github.com/yourusername/journey-genie.git
cd journey-genie

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install Python dependencies
pip install -r requirements.txt
```

### Step 3: Configure Directories

```bash
# Auto-create required directories
python -c "from config import Config; Config.ensure_directories()"
```

This creates:
- `data/` - For JSONL notes files
- `photos/` - For travel photos organized by location
- `output/` - For generated PDF itineraries

---

## Usage

### Option 1: Web Interface (Recommended)

The web interface provides the easiest way to generate itineraries:

```bash
python app.py
```

Then open `http://localhost:5000` and:
1. **Upload** your JSONL notes file and photos (as individual files or ZIP)
2. **Configure** destination name, trip duration, and content options
3. **Generate** - AI processes your content (typically 2-5 minutes)
4. **Download** your professionally formatted PDF

### Option 2: Command Line

For automation or scripting:

```bash
python travel_itinerary_generator.py
```

This will process files from the `data/` and `photos/` directories and save PDFs to `output/`.

---

## Data Format

### JSONL Notes Format

Create a `.jsonl` file where each line is a JSON object describing a place:

```json
{"place": "Oia Village", "notes": "Famous for sunset views and blue-domed churches. Best sunset spot is near the castle ruins.", "category": "village", "insider_tips": ["Arrive 45 minutes early for sunset", "Visit early morning to avoid crowds"]}
{"place": "Red Beach", "notes": "Unique red volcanic sand beach. Accessible via short hike from parking area.", "category": "beach", "insider_tips": ["Bring water shoes - rocks can be sharp", "Go in morning for better photos"]}
```

**Required Fields:**
- `place` - Name of the location
- `notes` - Your description and observations

**Optional Fields:**
- `category` - Type (beach, museum, restaurant, village, etc.)
- `coordinates` - [latitude, longitude]
- `insider_tips` - Array of practical advice

### Photo Organization

Organize photos in subdirectories by location:

```
photos/
├── Oia_Village/
│   ├── sunset_view.jpg
│   ├── blue_domes.jpg
│   └── narrow_streets.jpg
├── Red_Beach/
│   ├── beach_panorama.jpg
│   └── red_cliffs.jpg
└── Ancient_Akrotiri/
    ├── excavation.jpg
    └── frescoes.jpg
```

**Tips:**
- Use descriptive filenames
- Match folder names to the `place` field in your JSONL
- Supported formats: JPG, JPEG, PNG
- Images are automatically optimized for PDF output

---

## Configuration

### Environment Variables

Create a `.env` file for configuration:

```env
OLLAMA_URL=http://localhost:11434
TEXT_MODEL=llama3.2
VISION_MODEL=llava
FLASK_SECRET_KEY=your-secret-key-here
```

### Model Settings

Edit `config.py` to customize AI behavior:

```python
class Config:
    TEXT_MODEL = "llama3.2"      # Text generation model
    VISION_MODEL = "llava"       # Image captioning model
    TEMPERATURE = 0.7            # Creativity (0.0-1.0)
    MAX_TOKENS = 2000            # Response length
```

**Model Options:**
- For text: `llama3.2`, `llama3.1`, `mistral`, `mixtral`, etc.
- For images: `llava`, `llava:13b`, `bakllava`

Higher temperature = more creative; lower = more factual.

---

## PDF Output

### Content Sections

Generated PDFs include:

1. **Title Page** - Destination name and overview
2. **Cultural Insights** - Local customs, traditions, food culture
3. **Historical Context** - Key events and architectural significance
4. **Day-by-Day Itinerary** - Your notes organized by day with timing
5. **Photo Galleries** - Optimized images with AI-generated captions
6. **Insider Tips** - Your recommendations highlighted in boxes

### Styling

PDFs feature:
- Clean, modern layout
- Consistent typography
- Color-coded sections
- Optimized images
- Print-ready formatting

You can customize colors, fonts, and layout by editing the `create_styled_pdf()` method in `travel_itinerary_generator.py`.

---

## Advanced Topics

### Custom AI Prompts

Modify prompts in `travel_itinerary_generator.py` to change the writing style:

```python
system_prompt = """You are an expert travel writer specializing in sustainable tourism.
Focus on authentic experiences and responsible travel practices."""

cultural_prompt = f"""Generate cultural insights about {destination} focusing on:
- Traditional crafts and local artisans
- Food culture and culinary traditions
- Social customs and etiquette
- Seasonal festivals"""
```

### PDF Styling Customization

Edit the PDF styles in the generator:

```python
# Custom color scheme
title_color = colors.HexColor('#1E3A8A')  # Deep blue
accent_color = colors.HexColor('#F59E0B')  # Amber
```

### Performance Optimization

For large photo collections:

```python
# Adjust in config.py
MAX_IMAGE_SIZE = (600, 400)  # Smaller images = faster processing
BATCH_SIZE = 5               # Process 5 photos at a time
```

### Using Different Models

Try different Ollama models for varied results:

```bash
# Alternative text models
ollama pull mistral      # Fast and capable
ollama pull mixtral      # More powerful
ollama pull llama3.1     # Latest LLaMA

# Alternative vision models
ollama pull llava:13b    # More detailed captions
ollama pull bakllava     # Alternative vision model
```

Update `config.py` to use them:

```python
TEXT_MODEL = "mistral"
VISION_MODEL = "llava:13b"
```

---

## Troubleshooting

### Ollama Connection Failed

```bash
# Check if Ollama is running
ollama list

# Start Ollama service
ollama serve

# Test connection
curl http://localhost:11434/api/tags
```

### Model Not Found

```bash
# Pull required models
ollama pull llama3.2
ollama pull llava

# List installed models
ollama list
```

### Memory Issues

If processing fails with large photos:

```python
# Reduce image size in config.py
MAX_IMAGE_SIZE = (400, 300)  # Smaller dimensions
BATCH_SIZE = 3               # Fewer images at once
```

### Slow Generation

```python
# Optimize model settings in config.py
TEMPERATURE = 0.5      # Lower = faster but less creative
MAX_TOKENS = 1000      # Shorter responses
```

### PDF Generation Errors

```bash
# Ensure reportlab is properly installed
pip install --upgrade reportlab pillow
```

### Enable Debug Logging

```python
# Add to your script
import logging
logging.basicConfig(level=logging.DEBUG)
```

---

## Tech Stack

- **Backend**: Python 3.8+
- **AI Models**: Ollama (GPT-OSS, LLaVA)
- **PDF Generation**: ReportLab
- **Web Framework**: Flask
- **Image Processing**: Pillow (PIL)

---

## Deployment

### Local Production Server

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

### Docker

Create a `Dockerfile`:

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
docker build -t journey-genie .
docker run -p 5000:5000 journey-genie
```

---

## Contributing

Contributions are welcome! Feel free to:
- Report bugs via GitHub issues
- Suggest new features
- Submit pull requests

---

## License

See [LICENSE](LICENSE) file for details.

---

## Example Workflow

Here's a complete example:

### 1. Create Notes File

Save as `data/paris_trip.jsonl`:
```json
{"place": "Eiffel Tower", "notes": "Iconic iron lattice tower. Best views from Trocadéro. Avoid crowds by visiting early morning.", "category": "landmark", "insider_tips": ["Book skip-the-line tickets online", "Visit at sunset for golden hour"]}
{"place": "Louvre Museum", "notes": "World's largest art museum, home to Mona Lisa. Plan at least 3 hours.", "category": "museum", "insider_tips": ["Enter through Carrousel entrance to avoid crowds", "Wednesday/Friday open until 9:45 PM"]}
```

### 2. Add Photos

```
photos/
├── Eiffel_Tower/
│   ├── tower_day.jpg
│   └── tower_sunset.jpg
└── Louvre_Museum/
    ├── entrance.jpg
    └── mona_lisa.jpg
```

### 3. Generate

```bash
python app.py
# Upload files via web interface at http://localhost:5000
```

### 4. Get Your PDF

Download a professional PDF with:
- Beautiful title page
- Cultural insights about Paris
- Historical background
- Your itinerary with enhanced descriptions
- Photos with AI captions
- Your insider tips highlighted

**Processing time**: 2-5 minutes depending on photo count.

---

**Happy Travels! Safe journeys and amazing adventures await!**
