import json
import asyncio
import aiohttp
import base64
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from PIL import Image, ImageDraw, ImageFont
import requests
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as RLImage, PageBreak, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
import io
import tempfile
import logging
import os

@dataclass
class PlaceNote:
    place: str
    notes: str
    coordinates: Optional[tuple] = None
    category: Optional[str] = None
    insider_tips: Optional[List[str]] = None

@dataclass
class PhotoMetadata:
    path: str
    place: str
    caption: Optional[str] = None
    processed_path: Optional[str] = None

class OllamaClient:
    """Client for interacting with Ollama models"""
    
    def __init__(self, base_url: str = "http://localhost:11434"):
        self.base_url = base_url
    
    async def generate_text(self, model: str, prompt: str, system_prompt: str = "") -> str:
        """Generate text using Ollama model"""
        url = f"{self.base_url}/api/generate"
        payload = {
            "model": model,
            "prompt": prompt,
            "system": system_prompt,
            "stream": False,
            "options": {
                "temperature": 0.7,
                "top_p": 0.9,
            }
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload) as response:
                result = await response.json()
                return result.get("response", "")
    
    async def generate_image_caption(self, model: str, image_path: str, place_context: str) -> str:
        """Generate caption for image using LLaVA or similar vision model"""
        # Convert image to base64
        with open(image_path, "rb") as image_file:
            image_data = base64.b64encode(image_file.read()).decode('utf-8')
        
        url = f"{self.base_url}/api/generate"
        payload = {
            "model": model,
            "prompt": f"Describe this image taken at {place_context}. Focus on what makes this place special and unique. Write an engaging caption for a travel blog.",
            "images": [image_data],
            "stream": False
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload) as response:
                result = await response.json()
                return result.get("response", "")
class ContentGenerationError(Exception):
    """Custom exception for content generation failures"""
    pass

class TravelItineraryGenerator:
    """Enhanced generator with robust error handling and fallbacks"""
    
    def __init__(self, ollama_url: str = "http://localhost:11434"):
        self.ollama = OllamaClient(ollama_url)
        self.text_model = "llama3.2"
        self.vision_model = "llava"
        self.logger = logging.getLogger(__name__)
        
        # Timeout and retry settings
        self.generation_timeout = 120  # 2 minutes per generation
        self.max_retries = 3
        self.retry_delay = 5  # seconds
     
        
    def load_place_notes(self, jsonl_file: str) -> List[PlaceNote]:
        """Load place notes from JSONL file"""
        notes = []
        with open(jsonl_file, 'r', encoding='utf-8') as f:
            for line in f:
                data = json.loads(line.strip())
                note = PlaceNote(
                    place=data.get('place', ''),
                    notes=data.get('notes', ''),
                    coordinates=data.get('coordinates'),
                    category=data.get('category'),
                    insider_tips=data.get('insider_tips', [])
                )
                notes.append(note)
        return notes
    
    def load_photos(self, photo_directory: str) -> List[PhotoMetadata]:
        """Load and catalog photos from directory"""
        photos = []
        photo_dir = Path(photo_directory)
        
        for photo_path in photo_dir.glob("**/*.{jpg,jpeg,png,JPG,JPEG,PNG}"):
            # Try to extract place name from filename or folder structure
            place_name = self._extract_place_from_path(photo_path)
            photo = PhotoMetadata(
                path=str(photo_path),
                place=place_name
            )
            photos.append(photo)
        
        return photos
    
    def _extract_place_from_path(self, path: Path) -> str:
        """Extract place name from file path"""
        # Simple heuristic - use parent directory name or filename
        place = path.parent.name
        if place.lower() in ['photos', 'images', 'pics']:
            place = path.stem
        return place.replace('_', ' ').replace('-', ' ').title()
    
    async def generate_captions(self, photos: List[PhotoMetadata]) -> List[PhotoMetadata]:
        """Generate captions for all photos using LLaVA"""
        print("Generating photo captions...")
        
        for i, photo in enumerate(photos):
            try:
                caption = await self.ollama.generate_image_caption(
                    self.vision_model, 
                    photo.path, 
                    photo.place
                )
                photo.caption = caption
                print(f"Generated caption {i+1}/{len(photos)} for {photo.place}")
            except Exception as e:
                print(f"Error generating caption for {photo.path}: {e}")
                photo.caption = f"Beautiful view of {photo.place}"
        
        return photos
    
    def resize_images(self, photos: List[PhotoMetadata], max_size: tuple = (800, 600)) -> List[PhotoMetadata]:
        """Resize images for PDF inclusion"""
        print("Resizing images...")
        
        for photo in photos:
            try:
                with Image.open(photo.path) as img:
                    # Resize maintaining aspect ratio
                    img.thumbnail(max_size, Image.Resampling.LANCZOS)
                    
                    # Save resized image
                    temp_path = f"temp_resized_{Path(photo.path).stem}.jpg"
                    img.save(temp_path, "JPEG", quality=85)
                    photo.processed_path = temp_path
                    
            except Exception as e:
                print(f"Error resizing {photo.path}: {e}")
        
        return photos
    
    async def test_ollama_connection(self) -> bool:
        """Test if Ollama is accessible and models are available"""
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
                # Test basic connection
                async with session.get(f"{self.ollama.base_url}/api/tags") as response:
                    if response.status != 200:
                        return False
                    
                    data = await response.json()
                    available_models = [model['name'] for model in data.get('models', [])]
                    
                    # Check if required models are available
                    if self.text_model not in available_models:
                        self.logger.error(f"Text model {self.text_model} not found. Available: {available_models}")
                        return False
                    
                    if self.vision_model not in available_models:
                        self.logger.error(f"Vision model {self.vision_model} not found. Available: {available_models}")
                        return False
                    
                    return True
                    
        except Exception as e:
            self.logger.error(f"Ollama connection test failed: {e}")
            return False
    
    async def generate_with_retry(self, model: str, prompt: str, system_prompt: str = "", 
                                context_type: str = "content") -> str:
        """Generate content with retry logic and validation"""
        
        for attempt in range(self.max_retries):
            try:
                self.logger.info(f"Generating {context_type}, attempt {attempt + 1}/{self.max_retries}")
                
                # Add timeout to prevent hanging
                result = await asyncio.wait_for(
                    self.ollama.generate_text(model, prompt, system_prompt),
                    timeout=self.generation_timeout
                )
                
                # Validate result
                if not result or len(result.strip()) < 50:
                    raise ContentGenerationError(f"Generated {context_type} too short: {len(result.strip())} chars")
                
                # Additional validation based on content type
                if context_type == "overview" and len(result.strip()) < 100:
                    raise ContentGenerationError("Overview too brief")
                
                if context_type == "day_content" and not any(word in result.lower() for word in ['visit', 'explore', 'see', 'experience']):
                    raise ContentGenerationError("Day content doesn't contain activity words")
                
                self.logger.info(f"Successfully generated {context_type}: {len(result)} chars")
                return result.strip()
                
            except asyncio.TimeoutError:
                self.logger.warning(f"Timeout generating {context_type}, attempt {attempt + 1}")
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(self.retry_delay)
                    continue
                else:
                    raise ContentGenerationError(f"Timeout generating {context_type} after {self.max_retries} attempts")
                    
            except Exception as e:
                self.logger.warning(f"Error generating {context_type}, attempt {attempt + 1}: {e}")
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(self.retry_delay)
                    continue
                else:
                    raise ContentGenerationError(f"Failed to generate {context_type}: {str(e)}")
        
        # Fallback - should not reach here
        raise ContentGenerationError(f"Exhausted all retries for {context_type}")
    
    def create_fallback_content(self, destination: str, duration: int, notes: List[PlaceNote]) -> Dict[str, Any]:
        """Create fallback content when AI generation fails"""
        self.logger.info("Creating fallback content due to AI generation failure")
        
        # Create basic overview from notes
        places_mentioned = [note.place for note in notes[:5]]  # First 5 places
        overview = f"Discover the highlights of {destination} in this {duration}-day journey. " \
                  f"This itinerary covers must-see locations including {', '.join(places_mentioned[:-1])}, " \
                  f"and {places_mentioned[-1]}. Each location has been carefully selected based on local insights " \
                  f"and traveler recommendations."
        
        # Create basic daily structure
        days = []
        places_per_day = max(1, len(notes) // duration)
        
        for day in range(1, duration + 1):
            start_idx = (day - 1) * places_per_day
            end_idx = min(start_idx + places_per_day, len(notes))
            day_places = notes[start_idx:end_idx]
            
            if not day_places:  # If no places for this day
                day_content = f"Day {day}: Free day for personal exploration and relaxation in {destination}. " \
                             f"Consider revisiting favorite spots or discovering new areas at your own pace."
            else:
                day_content = f"Day {day} focuses on exploring {', '.join([p.place for p in day_places])}. "
                for place in day_places:
                    day_content += f"\n\n{place.place}: {place.notes}"
                    if place.insider_tips:
                        day_content += f"\n💡 Insider Tips: {' • '.join(place.insider_tips)}"
            
            days.append({
                'day': day,
                'content': day_content,
                'places': [p.place for p in day_places]
            })
        
        # Basic cultural and historical content
        cultural_insights = f"When visiting {destination}, it's important to respect local customs and traditions. " \
                           f"Take time to interact with locals, try authentic cuisine, and participate in cultural experiences. " \
                           f"Learning a few basic phrases in the local language is always appreciated."
        
        historical_context = f"{destination} has a rich history that has shaped its modern character. " \
                            f"The architecture, cuisine, and cultural practices you'll encounter during your visit " \
                            f"are all influenced by centuries of historical development and cultural exchange."
        
        return {
            'destination': destination,
            'duration': duration,
            'overview': overview,
            'days': days,
            'cultural_insights': cultural_insights,
            'historical_context': historical_context,
            'content_source': 'fallback'
        }
    
    async def generate_itinerary_content(self, destination: str, duration: int, 
                                       notes: List[PlaceNote], photos: List[PhotoMetadata]) -> Dict[str, Any]:
        """Generate comprehensive itinerary content with robust error handling"""
        
        # Test connection first
        if not await self.test_ollama_connection():
            self.logger.error("Ollama connection failed, using fallback content")
            return self.create_fallback_content(destination, duration, notes)
        
        try:
            # Prepare context
            notes_context = "\n".join([f"- {note.place}: {note.notes}" for note in notes[:10]])  # Limit context size
            insider_tips = []
            for note in notes:
                if note.insider_tips:
                    insider_tips.extend(note.insider_tips[:3])  # Limit tips per place
            
            system_prompt = """You are an expert travel writer creating engaging, detailed itineraries. 
            Focus on practical advice, cultural insights, and specific recommendations. 
            Write in an informative, engaging style. Always provide substantial content - aim for at least 150 words per section.
            Include specific details about timing, activities, and what makes each place special."""
            
            # Generate overview with validation
            overview_prompt = f"""Create a compelling overview for a {duration}-day trip to {destination}.
            
            Context about places to visit:
            {notes_context}
            
            Requirements:
            - Write at least 150 words
            - Highlight what makes {destination} unique
            - Mention key attractions and experiences
            - Set expectations for the {duration}-day journey
            - Be specific and engaging
            
            Write a comprehensive overview now:"""
            
            overview = await self.generate_with_retry(
                self.text_model, overview_prompt, system_prompt, "overview"
            )
            
            # Generate day-by-day content
            days = []
            places_per_day = max(1, len(notes) // duration)
            
            for day in range(1, duration + 1):
                start_idx = (day - 1) * places_per_day
                end_idx = min(start_idx + places_per_day, len(notes))
                day_places = notes[start_idx:end_idx]
                
                if day_places:
                    places_info = "\n".join([f"- {p.place}: {p.notes}" for p in day_places])
                    
                    day_prompt = f"""Create a detailed day {day} itinerary for {destination}.
                    
                    Places to include today:
                    {places_info}
                    
                    Requirements:
                    - Write at least 200 words
                    - Include specific timing suggestions (morning, afternoon, evening)
                    - Explain what makes each place special
                    - Add practical tips for visiting
                    - Suggest logical flow between locations
                    - Include transportation suggestions
                    
                    Write a comprehensive day {day} plan now:"""
                    
                    day_content = await self.generate_with_retry(
                        self.text_model, day_prompt, system_prompt, f"day_{day}_content"
                    )
                    
                    days.append({
                        'day': day,
                        'content': day_content,
                        'places': [p.place for p in day_places]
                    })
                else:
                    # Fallback for days without specific places
                    days.append({
                        'day': day,
                        'content': f"Day {day}: Flexible exploration day in {destination}. Use this time to revisit favorite spots, explore neighborhoods you haven't seen, or take a relaxing break from the itinerary.",
                        'places': []
                    })
            
            # Generate cultural insights
            culture_prompt = f"""Write detailed cultural insights about {destination} for travelers.
            
            Include information about:
            - Local customs and etiquette
            - Food culture and dining practices
            - Social interactions and communication styles
            - Traditional arts, crafts, or practices
            - Seasonal celebrations or festivals
            
            Write at least 150 words with practical advice for respectful cultural interaction:"""
            
            cultural_insights = await self.generate_with_retry(
                self.text_model, culture_prompt, system_prompt, "cultural_insights"
            )
            
            # Generate historical context
            history_prompt = f"""Write engaging historical context about {destination} for travelers.
            
            Include information about:
            - Key historical periods and events
            - How history shaped the modern destination
            - Architectural and cultural legacies
            - Historical sites and their significance
            - Evolution of the local culture
            
            Write at least 150 words that help travelers understand the place they're visiting:"""
            
            historical_context = await self.generate_with_retry(
                self.text_model, history_prompt, system_prompt, "historical_context"
            )
            
            # Final validation
            result = {
                'destination': destination,
                'duration': duration,
                'overview': overview,
                'days': days,
                'cultural_insights': cultural_insights,
                'historical_context': historical_context,
                'insider_tips': insider_tips[:10],  # Limit to 10 tips
                'photos': photos,
                'content_source': 'ai_generated'
            }
            
            # Validate final result
            if not result['overview'] or len(result['days']) == 0:
                raise ContentGenerationError("Final validation failed: missing overview or days")
            
            self.logger.info(f"Successfully generated complete itinerary for {destination}")
            return result
            
        except Exception as e:
            self.logger.error(f"AI content generation failed: {e}")
            self.logger.info("Falling back to template-based content")
            return self.create_fallback_content(destination, duration, notes)
    
    async def generate_captions_robust(self, photos: List[PhotoMetadata]) -> List[PhotoMetadata]:
        """Generate captions with robust error handling"""
        if not await self.test_ollama_connection():
            self.logger.warning("Ollama not available for captions, using fallback captions")
            for photo in photos:
                photo.caption = f"Beautiful view of {photo.place} - a memorable spot worth visiting."
            return photos
        
        self.logger.info(f"Generating captions for {len(photos)} photos")
        
        for i, photo in enumerate(photos):
            try:
                caption = await asyncio.wait_for(
                    self.ollama.generate_image_caption(self.vision_model, photo.path, photo.place),
                    timeout=30  # Shorter timeout for individual captions
                )
                
                if caption and len(caption.strip()) > 20:
                    photo.caption = caption.strip()
                    self.logger.info(f"Generated caption {i+1}/{len(photos)}")
                else:
                    raise Exception("Caption too short or empty")
                    
            except Exception as e:
                self.logger.warning(f"Failed to generate caption for {photo.path}: {e}")
                # Fallback caption
                photo.caption = f"A captivating view of {photo.place}, showcasing the unique character and beauty of this destination."
        
        return photos

# Enhanced OllamaClient with better error handling
class RobustOllamaClient:
    def __init__(self, base_url: str = "http://localhost:11434"):
        self.base_url = base_url
        self.session_timeout = aiohttp.ClientTimeout(total=120, connect=10)
    
    async def generate_text(self, model: str, prompt: str, system_prompt: str = "") -> str:
        """Generate text with robust error handling"""
        url = f"{self.base_url}/api/generate"
        payload = {
            "model": model,
            "prompt": prompt,
            "system": system_prompt,
            "stream": False,
            "options": {
                "temperature": 0.7,
                "top_p": 0.9,
                "num_predict": 2000,  # Ensure substantial output
                "stop": []  # Remove any stop sequences
            }
        }
        
        async with aiohttp.ClientSession(timeout=self.session_timeout) as session:
            try:
                async with session.post(url, json=payload) as response:
                    if response.status != 200:
                        raise Exception(f"HTTP {response.status}: {await response.text()}")
                    
                    result = await response.json()
                    
                    if 'error' in result:
                        raise Exception(f"Ollama error: {result['error']}")
                    
                    content = result.get("response", "").strip()
                    if not content:
                        raise Exception("Empty response from Ollama")
                    
                    return content
                    
            except aiohttp.ClientError as e:
                raise Exception(f"Network error: {e}")
            except asyncio.TimeoutError:
                raise Exception("Request timed out")
    
    async def generate_image_caption(self, model: str, image_path: str, place_context: str) -> str:
        """Generate image caption with error handling"""
        try:
            # Check if image file exists and is readable
            if not Path(image_path).exists():
                raise Exception(f"Image file not found: {image_path}")
            
            # Convert image to base64
            with open(image_path, "rb") as image_file:
                image_data = base64.b64encode(image_file.read()).decode('utf-8')
            
            url = f"{self.base_url}/api/generate"
            payload = {
                "model": model,
                "prompt": f"Describe this image taken at {place_context}. Write a engaging 1-2 sentence caption for a travel blog that captures what makes this place special.",
                "images": [image_data],
                "stream": False,
                "options": {
                    "temperature": 0.6,
                    "num_predict": 100  # Shorter for captions
                }
            }
            
            async with aiohttp.ClientSession(timeout=self.session_timeout) as session:
                async with session.post(url, json=payload) as response:
                    if response.status != 200:
                        raise Exception(f"HTTP {response.status}")
                    
                    result = await response.json()
                    caption = result.get("response", "").strip()
                    
                    if not caption:
                        raise Exception("Empty caption response")
                    
                    return caption
                    
        except Exception as e:
            raise Exception(f"Caption generation failed: {e}")

# Diagnostic function to test the system
async def diagnose_system():
    """Diagnose common issues with the system"""
    print("🔍 Diagnosing Travel Itinerary Generator System...")
    
    generator = RobustTravelItineraryGenerator()
    
    # Test 1: Ollama connection
    print("\n1. Testing Ollama connection...")
    try:
        if await generator.test_ollama_connection():
            print("✅ Ollama connection successful")
            
            # List available models
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{generator.ollama.base_url}/api/tags") as response:
                    data = await response.json()
                    models = [model['name'] for model in data.get('models', [])]
                    print(f"📋 Available models: {models}")
        else:
            print("❌ Ollama connection failed")
            print("   💡 Try: ollama serve")
            print("   💡 Check if models are pulled: ollama list")
    except Exception as e:
        print(f"❌ Connection error: {e}")
    
    # Test 2: Simple text generation
    print("\n2. Testing text generation...")
    try:
        test_result = await generator.generate_with_retry(
            generator.text_model,
            "Write a brief description of Paris in 50 words.",
            "",
            "test"
        )
        print(f"✅ Text generation working: {len(test_result)} characters")
        print(f"   Sample: {test_result[:100]}...")
    except Exception as e:
        print(f"❌ Text generation failed: {e}")
    
    print("\n🔍 Diagnosis complete!")

if __name__ == "__main__":
    # Run diagnostics
    asyncio.run(diagnose_system())