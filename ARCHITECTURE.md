# AI Agents Architecture

## Overview

Journey Genie implements a **multi-agent AI system** that orchestrates specialized AI agents to generate personalized travel itineraries. The architecture follows a **pipeline-based orchestration pattern** with asynchronous execution, error resilience, and graceful degradation.

## System Architecture

### High-Level Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        Flask Web Interface                      │
│                  (Request Handler & Status API)                 │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│              TravelItineraryGenerator (Orchestrator)            │
│                     Multi-Agent Coordinator                     │
└────┬────────────┬────────────┬────────────┬────────────┬────────┘
     │            │            │            │            │
     ▼            ▼            ▼            ▼            ▼
┌─────────┐ ┌──────────┐ ┌─────────┐ ┌─────────┐ ┌──────────┐
│ Data    │ │  Photo   │ │ Content │ │  Image  │ │   PDF    │
│ Loader  │ │ Analyst  │ │Generator│ │Processor│ │ Builder  │
│ Agent   │ │  Agent   │ │  Agent  │ │  Agent  │ │  Agent   │
└────┬────┘ └────┬─────┘ └────┬────┘ └────┬────┘ └────┬─────┘
     │           │            │            │            │
     │           ▼            ▼            │            │
     │      ┌────────────────────┐         │            │
     │      │   Ollama Service   │         │            │
     │      │  (LLM Inference)   │         │            │
     │      ├────────┬───────────┤         │            │
     │      │ LLaVA  │  LLaMA    │         │            │
     │      │(Vision)│  (Text)   │         │            │
     │      └────────┴───────────┘         │            │
     │                                     │            │
     └──────────────┬──────────────────────┴────────────┘
                    ▼
            ┌──────────────┐
            │ PDF Output   │
            └──────────────┘
```

## Core Components

### 1. Orchestrator Agent: `TravelItineraryGenerator`

**Location:** `travel_itinerary_generator.py:83-476`

The main orchestrator coordinates all specialized agents through a 7-stage pipeline:

```python
class TravelItineraryGenerator:
    """
    Main orchestrator agent that manages the entire itinerary generation pipeline.
    Coordinates multiple specialized agents and handles state transitions.
    """
```

**Responsibilities:**
- Pipeline state management
- Agent coordination and sequencing
- Error recovery and retry logic
- Progress tracking and reporting
- Fallback content generation

**State Machine:**
```
INITIALIZING → LOADING_DATA → GENERATING_CAPTIONS → PROCESSING_IMAGES
→ GENERATING_CONTENT → CREATING_PDF → COMPLETED
```

### 2. LLM Client Agents

#### OllamaClient
**Location:** `travel_itinerary_generator.py:36-78`

Base agent for communicating with Ollama's LLM service.

```python
class OllamaClient:
    """Direct API client for Ollama LLM interactions."""

    async def generate_text(self, prompt, system_prompt, model, params)
    async def generate_image_caption(self, image_path, prompt, model)
```

**Features:**
- Async HTTP communication via aiohttp
- Support for both text and vision models
- Configurable temperature, top-p, and token limits

#### RobustOllamaClient
**Location:** `travel_itinerary_generator.py:479-559`

Enhanced client with production-grade error handling.

```python
class RobustOllamaClient(OllamaClient):
    """Enhanced client with timeout handling and response validation."""
```

**Features:**
- Timeout enforcement (120s per request)
- Response validation
- Better error messages and logging
- Graceful failure handling

### 3. Specialized Agent Roles

The system uses **prompt engineering** to create specialized agent personas:

#### 3.1 Travel Writer Agent

**Purpose:** Generate engaging itinerary content
**Model:** LLaMA 3.2 (text generation)
**Temperature:** 0.7 (creative but coherent)

**Capabilities:**
- Destination overviews
- Day-by-day itineraries
- Cultural insights
- Historical context
- Practical travel tips

**Quality Controls:**
- Minimum 150 words per section
- Activity keyword validation
- Content coherence checks

**System Prompt:**
```
You are a knowledgeable travel writer creating engaging, practical itineraries.
Focus on cultural insights, local experiences, and detailed recommendations.
```

#### 3.2 Photo Analyst Agent

**Purpose:** Generate contextual image captions
**Model:** LLaVA (vision-language model)
**Temperature:** 0.6 (factual and descriptive)

**Capabilities:**
- Image understanding and description
- Location-aware context
- Blog-ready captions (1-2 sentences)
- Visual element identification

**System Prompt:**
```
Describe this image in 1-2 sentences suitable for a travel blog.
Focus on what makes this location special and memorable.
```

#### 3.3 Content Validator Agent

**Purpose:** Ensure generated content meets quality standards
**Implementation:** Rule-based validation logic

**Validation Rules:**
- Minimum character counts (50-150 chars)
- Activity keyword presence
- Non-empty response checks
- Format compliance

**Location:** `travel_itinerary_generator.py:generate_with_retry()`

#### 3.4 Data Loader Agent

**Purpose:** Parse and validate input data
**Implementation:** Synchronous validation logic

**Responsibilities:**
- JSONL parsing and validation
- Photo directory cataloging
- Location keyword extraction
- Photo-to-place matching

**Location:** `travel_itinerary_generator.py:load_data()`, `utils.py`

#### 3.5 Image Processor Agent

**Purpose:** Optimize images for PDF inclusion
**Implementation:** Pillow-based image processing

**Responsibilities:**
- Image resizing and optimization
- Format conversion (RGBA → RGB)
- Quality optimization (85% JPEG)
- Batch processing with delays

**Location:** `utils.py:optimize_image_for_pdf()`, `utils.py:batch_process_images()`

#### 3.6 PDF Builder Agent

**Purpose:** Assemble styled PDF documents
**Implementation:** ReportLab document generation

**Responsibilities:**
- Typography and layout
- Color-coded sections
- Image embedding
- Table formatting
- Print-ready output

**Location:** `travel_itinerary_generator.py:create_pdf()`

## Agent Communication Patterns

### 1. Orchestrator-to-Agent Pattern

The orchestrator uses **async/await** to coordinate agents:

```python
async def generate_itinerary(self, ...):
    # Sequential pipeline with async agents
    await self.load_data(notes_path, photos_dir)
    captions = await self.generate_captions(self.photos)
    content = await self.generate_itinerary_content(...)
    self.process_images_for_pdf(...)
    self.create_pdf(...)
```

### 2. Agent-to-LLM Pattern

Agents communicate with LLMs via HTTP API:

```python
async with aiohttp.ClientSession() as session:
    async with session.post(
        f"{self.base_url}/api/generate",
        json=payload,
        timeout=aiohttp.ClientTimeout(total=timeout)
    ) as response:
        result = await response.json()
```

### 3. Retry and Fallback Pattern

Multi-layer error recovery:

```python
def generate_with_retry(func, max_retries=3):
    """Retry failed generations with exponential backoff."""
    for attempt in range(max_retries):
        try:
            result = await func()
            if validate_content(result):
                return result
        except Exception as e:
            if attempt < max_retries - 1:
                await asyncio.sleep(5 * (attempt + 1))
            else:
                return create_fallback_content()
```

### 4. Status Reporting Pattern

Agents report progress to the orchestrator:

```python
def update_status(self, stage, progress, message):
    """Update task status for frontend polling."""
    self.current_stage = stage
    self.progress = progress
    self.status_message = message
    # Status persisted in generation_tasks dict
```

## Asynchronous Execution Model

### Concurrency Strategy

1. **Async I/O for LLM Calls**
   - Non-blocking HTTP requests via aiohttp
   - Multiple caption generations in parallel
   - Prevents thread blocking

2. **Background Task Processing**
   - Flask routes spawn background threads
   - Long-running generation doesn't block web server
   - Task ID-based tracking for concurrent requests

3. **Status Polling**
   - Frontend polls `/status/<task_id>` endpoint
   - Updates UI with real-time progress
   - No WebSocket overhead

### Parallelization Opportunities

**Caption Generation:** Multiple photos processed concurrently
```python
caption_tasks = [
    self.generate_image_caption(photo.path, prompt)
    for photo in photos
]
captions = await asyncio.gather(*caption_tasks)
```

**Image Optimization:** Batch processing with delays
```python
def batch_process_images(photos, batch_size=5, delay=1):
    for i in range(0, len(photos), batch_size):
        batch = photos[i:i+batch_size]
        process_batch(batch)
        time.sleep(delay)  # Prevent system overload
```

## Error Handling and Resilience

### Multi-Layer Error Strategy

#### Layer 1: Connection Validation
```python
def test_ollama_connection(self):
    """Pre-flight check before generation starts."""
    try:
        response = requests.get(f"{base_url}/api/tags", timeout=5)
        return response.status_code == 200
    except:
        return False
```

#### Layer 2: Timeout Management
```python
async def generate_text(self, ...):
    try:
        async with asyncio.timeout(120):  # 2-minute timeout
            result = await self._call_llm(...)
    except asyncio.TimeoutError:
        raise ContentGenerationError("LLM request timed out")
```

#### Layer 3: Content Validation
```python
def validate_content(text, min_length=50):
    """Ensure generated content meets quality standards."""
    if not text or len(text.strip()) < min_length:
        return False
    if not contains_activity_keywords(text):
        return False
    return True
```

#### Layer 4: Graceful Fallback
```python
def create_fallback_content(self, notes):
    """Template-based content when LLM unavailable."""
    return {
        "overview": generate_overview_from_notes(notes),
        "day_by_day": create_daily_plans_from_notes(notes),
        "cultural_insights": extract_cultural_info(notes),
        # ... template-based sections
    }
```

### Retry Configuration

| Component | Max Retries | Delay | Timeout |
|-----------|-------------|-------|---------|
| Text Generation | 3 | 5s exponential | 120s |
| Caption Generation | 3 | 5s exponential | 30s |
| Ollama Connection | 1 | N/A | 5s |
| PDF Creation | 1 | N/A | 60s |

## Configuration and Customization

### Model Configuration

**File:** `config.py`

```python
class Config:
    # LLM Models
    TEXT_MODEL = "llama3.2"          # or mistral, mixtral, llama3.1
    VISION_MODEL = "llava"           # or llava:13b, bakllava

    # Generation Parameters
    TEMPERATURE = 0.7                # Creativity (0.0-1.0)
    TOP_P = 0.9                      # Nucleus sampling
    MAX_TOKENS = 2000                # Response length limit

    # Agent Behavior
    MAX_RETRIES = 3
    RETRY_DELAY = 5
    TIMEOUT = 120

    # Content Constraints
    IMAGES_PER_DAY = 2
    MIN_OVERVIEW_LENGTH = 150
    MIN_SECTION_LENGTH = 100
```

### Prompt Templates

**Travel Writer System Prompt:**
```python
SYSTEM_PROMPT_ITINERARY = """
You are a knowledgeable travel writer creating detailed, engaging itineraries.
Focus on:
- Cultural insights and local experiences
- Practical tips and logistics
- Hidden gems and authentic recommendations
- Historical and cultural context
Be specific, practical, and inspiring.
"""
```

**Photo Analyst System Prompt:**
```python
SYSTEM_PROMPT_CAPTION = """
You are analyzing travel photos to create engaging captions.
Describe what you see in 1-2 sentences suitable for a travel blog.
Focus on the location's unique character and visual appeal.
"""
```

## Data Flow

### Input Format

**JSONL Notes:**
```json
{
  "place": "Luxembourg City",
  "notes": "Medieval old town with cobblestone streets...",
  "category": "Historical Site",
  "coordinates": [49.6116, 6.1319],
  "insider_tips": ["Visit early morning", "Best viewpoint from Chemin de la Corniche"]
}
```

**Photo Organization:**
```
photos/
├── Luxembourg_City/
│   ├── castle.jpg
│   └── street_view.jpg
├── Vianden/
│   └── market.jpg
```

### Processing Pipeline

```
1. INITIALIZING
   ├─ Load config
   ├─ Validate Ollama connection
   └─ Check required models

2. LOADING_DATA
   ├─ Parse JSONL notes
   ├─ Catalog photo directories
   ├─ Extract location keywords
   └─ Create photo-to-place index

3. GENERATING_CAPTIONS
   ├─ For each photo:
   │   ├─ Async call to LLaVA model
   │   ├─ Validate caption quality
   │   └─ Store with metadata
   └─ Fallback to placeholders if failed

4. PROCESSING_IMAGES
   ├─ Batch resize images
   ├─ Convert formats (RGBA → RGB)
   ├─ Optimize for PDF (JPEG 85%)
   └─ Save to temp directory

5. GENERATING_CONTENT
   ├─ Generate overview (LLaMA)
   ├─ Generate day-by-day itinerary
   ├─ Generate cultural insights
   ├─ Generate historical context
   └─ Validate each section

6. CREATING_PDF
   ├─ Initialize ReportLab document
   ├─ Apply styling and typography
   ├─ Embed optimized images
   ├─ Add tables and sections
   └─ Save PDF to output directory

7. COMPLETED
   ├─ Cleanup temp files
   ├─ Validate PDF size (>50KB)
   └─ Update final status
```

### Output Format

**PDF Structure:**
```
┌─────────────────────────────────┐
│ Cover Page                      │
│ - Destination name              │
│ - Duration                      │
│ - Generation date               │
├─────────────────────────────────┤
│ Overview Section                │
│ - Destination introduction      │
│ - Key highlights                │
│ - Best time to visit            │
├─────────────────────────────────┤
│ Day-by-Day Itinerary            │
│ - Daily activities              │
│ - Recommended restaurants       │
│ - Photos with captions          │
├─────────────────────────────────┤
│ Cultural Insights               │
│ - Local customs                 │
│ - Language tips                 │
│ - Etiquette advice              │
├─────────────────────────────────┤
│ Historical Context              │
│ - Historical background         │
│ - Architectural highlights      │
│ - Notable figures               │
├─────────────────────────────────┤
│ Practical Information           │
│ - Transportation                │
│ - Currency and costs            │
│ - Safety tips                   │
└─────────────────────────────────┘
```

## Design Patterns

### Architectural Patterns

1. **Orchestrator Pattern**
   - Central coordinator manages specialized agents
   - Loose coupling between agents
   - Single source of truth for state

2. **Pipeline Pattern**
   - Sequential stages with clear dependencies
   - Each stage transforms data for next stage
   - Progress tracking at stage boundaries

3. **Async/Await Pattern**
   - Non-blocking I/O for LLM calls
   - Concurrent caption generation
   - Better resource utilization

4. **Background Task Pattern**
   - Web server doesn't block on long operations
   - Task ID-based tracking
   - Status polling for progress updates

5. **Graceful Degradation Pattern**
   - Fallback content when LLM unavailable
   - Partial functionality maintenance
   - Error recovery without crashes

### Software Design Patterns

6. **Client Pattern**
   - Clean abstraction over HTTP API
   - Separation of concerns
   - Testable interface

7. **Retry Pattern**
   - Exponential backoff on failures
   - Configurable retry limits
   - Resilience against transient errors

8. **Factory Pattern**
   - Configuration object creation
   - Directory structure initialization
   - Consistent setup across runs

9. **Dataclass Pattern**
   - Type-safe data structures
   - Immutable domain objects
   - Better code clarity

10. **Template Method Pattern**
    - Base fallback content templates
    - Override points for customization
    - Consistent structure across modes

## Performance Considerations

### Optimization Strategies

1. **Batch Processing**
   - Process images in batches of 5
   - Delay between batches prevents overload
   - Memory-efficient for large photo sets

2. **Async Concurrency**
   - Multiple caption generations in parallel
   - Non-blocking HTTP requests
   - Better CPU and I/O utilization

3. **Image Optimization**
   - Resize to max 800px width
   - JPEG compression at 85% quality
   - Reduces PDF file size by ~70%

4. **Caching Strategy**
   - Generated captions stored with metadata
   - Reuse captions if regeneration fails
   - Avoids redundant LLM calls

### Scalability Limits

| Component | Limit | Constraint |
|-----------|-------|------------|
| Photos per itinerary | ~100 | Memory and LLM timeouts |
| Concurrent requests | 5-10 | Ollama server capacity |
| PDF file size | <50MB | Browser download limits |
| Generation time | ~5-15 min | User patience threshold |

## Monitoring and Observability

### Logging Strategy

**File:** `utils.py:setup_logging()`

```python
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
```

**Log Levels:**
- **INFO:** Pipeline stage transitions, successful operations
- **WARNING:** Retry attempts, fallback activation
- **ERROR:** Failed LLM calls, validation failures
- **DEBUG:** Detailed agent communications (dev only)

### Status Tracking

**Real-time Progress:**
```python
generation_tasks = {
    "task_id": {
        "status": GenerationStatus.GENERATING_CAPTIONS,
        "progress": 45,
        "message": "Generating captions for 12 photos...",
        "time_estimate": "~8 minutes remaining"
    }
}
```

**Frontend Polling:**
- Poll interval: 2-5 seconds
- Status endpoint: `/status/<task_id>`
- Progress bar updates
- Stage-by-stage indicators

## Testing Strategies

### Unit Testing Approach

**Recommended Test Structure:**

```python
# tests/test_agents.py
class TestOllamaClient:
    async def test_generate_text_success(self):
        # Mock Ollama response
        # Assert correct prompt formatting

    async def test_generate_text_timeout(self):
        # Simulate timeout
        # Assert error handling

class TestTravelItineraryGenerator:
    def test_load_data_valid_jsonl(self):
        # Test JSONL parsing

    async def test_generate_captions_with_retry(self):
        # Test retry logic

    def test_create_fallback_content(self):
        # Test graceful degradation
```

### Integration Testing

```python
# tests/test_integration.py
class TestEndToEndPipeline:
    async def test_full_itinerary_generation(self):
        # Test complete pipeline with sample data
        # Verify PDF output quality

    async def test_pipeline_with_llm_failure(self):
        # Test fallback mechanisms
        # Ensure partial functionality
```

### Mocking Strategy

- Mock Ollama HTTP responses
- Use sample JSONL and photos
- Mock file system operations
- Validate agent interactions

## Future Enhancements

### Potential Improvements

1. **Multi-Modal Agents**
   - Audio guide generation (TTS)
   - Video clip recommendations
   - Interactive map generation

2. **Advanced Agent Coordination**
   - Agent voting for best content
   - Multi-agent debate for insights
   - Hierarchical agent teams

3. **Personalization Agents**
   - User preference learning
   - Budget optimization agent
   - Accessibility-aware planning

4. **Real-Time Agents**
   - Weather integration agent
   - Event discovery agent
   - Price monitoring agent

5. **Quality Assurance Agents**
   - Fact-checking agent (web search)
   - Grammar and style checker
   - Cultural sensitivity validator

## References

### Key Files

- **`travel_itinerary_generator.py`** - Core agent implementations
- **`app.py`** - Web interface and background task management
- **`config.py`** - Agent configuration and parameters
- **`utils.py`** - Utility agents and helper functions

### External Dependencies

- **Ollama** - Local LLM inference engine
- **LLaMA 3.2** - Text generation model
- **LLaVA** - Vision-language model
- **ReportLab** - PDF generation library
- **aiohttp** - Async HTTP client
- **Pillow** - Image processing library

### Design Philosophy

The Journey Genie AI agent architecture prioritizes:

1. **Modularity** - Specialized agents with clear responsibilities
2. **Resilience** - Multi-layer error handling and fallbacks
3. **Performance** - Async execution and batch processing
4. **Quality** - Content validation and retry mechanisms
5. **Maintainability** - Clean separation of concerns
6. **Scalability** - Async patterns for concurrent processing

---

**Document Version:** 1.0
**Last Updated:** 2025-11-06
**Authors:** Journey Genie Development Team
