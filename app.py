# app.py - Flask web interface
from flask import Flask, render_template, request, jsonify, send_file, flash, redirect, url_for
from werkzeug.utils import secure_filename
import asyncio
import os
import json
from pathlib import Path
import zipfile
import tempfile
from datetime import datetime
import threading
import uuid

# Import your main generator
from travel_itinerary_generator import TravelItineraryGenerator, PlaceNote, PhotoMetadata
from config import Config
from utils import setup_logging, validate_jsonl_format

app = Flask(__name__)
app.app_context().push()
app.secret_key = 'your-secret-key-change-this'
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max

# Ensure directories exist
Config.ensure_directories()
logger = setup_logging()

# Global storage for generation tasks
generation_tasks = {}

ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
ALLOWED_DATA_EXTENSIONS = {'jsonl', 'json'}

def allowed_file(filename, allowed_extensions):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in allowed_extensions

@app.route('/')
def index():
    """Main dashboard"""
    return render_template('index.html')

@app.route('/upload', methods=['GET', 'POST'])
def upload_files():
    """Handle file uploads"""
    if request.method == 'GET':
        return render_template('upload.html')
    
    task_id = str(uuid.uuid4())
    upload_dir = Config.TEMP_DIR / task_id
    upload_dir.mkdir(exist_ok=True)
    
    # Handle JSONL file upload
    jsonl_file = request.files.get('jsonl_file')
    if jsonl_file and allowed_file(jsonl_file.filename, ALLOWED_DATA_EXTENSIONS):
        jsonl_filename = secure_filename(jsonl_file.filename)
        jsonl_path = upload_dir / jsonl_filename
        jsonl_file.save(str(jsonl_path))
        
        # Validate JSONL format
        if not validate_jsonl_format(str(jsonl_path)):
            flash('Invalid JSONL format. Please check your file.', 'error')
            return redirect(url_for('upload_files'))
    else:
        flash('Please upload a valid JSONL file.', 'error')
        return redirect(url_for('upload_files'))
    
    # Handle photo uploads
    photos_uploaded = 0
    photos_dir = upload_dir / 'photos'
    photos_dir.mkdir(exist_ok=True)
    
    if 'photo_files' in request.files:
        photo_files = request.files.getlist('photo_files')
        for photo in photo_files:
            if photo and allowed_file(photo.filename, ALLOWED_IMAGE_EXTENSIONS):
                filename = secure_filename(photo.filename)
                photo_path = photos_dir / filename
                photo.save(str(photo_path))
                photos_uploaded += 1
    
    # Handle zip file upload
    zip_file = request.files.get('photos_zip')
    if zip_file and zip_file.filename.endswith('.zip'):
        zip_path = upload_dir / 'photos.zip'
        zip_file.save(str(zip_path))
        
        # Extract zip file
        with zipfile.ZipFile(str(zip_path), 'r') as zip_ref:
            for file_info in zip_ref.infolist():
                if not file_info.is_dir() and any(file_info.filename.lower().endswith(ext) for ext in ALLOWED_IMAGE_EXTENSIONS):
                    # Clean the filename and extract
                    clean_filename = secure_filename(os.path.basename(file_info.filename))
                    if clean_filename:
                        zip_ref.extract(file_info, str(photos_dir))
                        photos_uploaded += 1
    
    if photos_uploaded == 0:
        flash('No valid photos were uploaded.', 'warning')
    
    flash(f'Successfully uploaded JSONL file and {photos_uploaded} photos.', 'success')
    
    # Store upload info in session-like storage
    generation_tasks[task_id] = {
        'status': 'uploaded',
        'jsonl_path': str(jsonl_path),
        'photos_dir': str(photos_dir),
        'photos_count': photos_uploaded,
        'created_at': datetime.now().isoformat()
    }
    
    return redirect(url_for('configure_generation', task_id=task_id))

@app.route('/configure/<task_id>')
def configure_generation(task_id):
    """Configure generation parameters"""
    if task_id not in generation_tasks:
        flash('Invalid task ID', 'error')
        return redirect(url_for('index'))
    
    task_info = generation_tasks[task_id]
    return render_template('configure.html', task_id=task_id, task_info=task_info)
# Fixed version of the Flask app with proper status handling

import threading
import time
from datetime import datetime
from pathlib import Path

class GenerationStatus:
    """Enhanced status tracking for generation process"""
    
    UPLOADED = "uploaded"
    INITIALIZING = "initializing"
    LOADING_DATA = "loading_data"
    GENERATING_CAPTIONS = "generating_captions"
    PROCESSING_IMAGES = "processing_images"
    GENERATING_CONTENT = "generating_content"
    CREATING_PDF = "creating_pdf"
    COMPLETED = "completed"
    FAILED = "failed"

# Updated Flask routes with proper status handling

@app.route('/generate/<task_id>', methods=['POST'])
def start_generation(task_id):
    """Start itinerary generation with proper status tracking"""
    if task_id not in generation_tasks:
        return jsonify({'error': 'Invalid task ID'}), 400
    
    # Get form data
    destination = request.form.get('destination', 'Unknown Destination')
    duration = int(request.form.get('duration', 3))
    style = request.form.get('style', 'balanced')
    include_history = request.form.get('include_history') == 'on'
    include_culture = request.form.get('include_culture') == 'on'
    include_tips = request.form.get('include_tips') == 'on'
    
    # Update task info
    generation_tasks[task_id].update({
        'destination': destination,
        'duration': duration,
        'style': style,
        'options': {
            'include_history': include_history,
            'include_culture': include_culture,
            'include_tips': include_tips
        },
        'status': GenerationStatus.INITIALIZING,
        'progress': 0,
        'current_step': 'Initializing generation...',
        'steps_completed': 0,
        'total_steps': 6
    })
    
    def update_status(status, step_description, progress=None):
        """Helper function to update generation status"""
        generation_tasks[task_id]['status'] = status
        generation_tasks[task_id]['current_step'] = step_description
        generation_tasks[task_id]['last_updated'] = datetime.now().isoformat()
        if progress is not None:
            generation_tasks[task_id]['progress'] = progress
    
    def run_generation():
        """Background generation with detailed status updates"""
        try:
            # Step 1: Initialize
            update_status(GenerationStatus.LOADING_DATA, "Loading travel notes and photos...", 10)
            time.sleep(1)  # Allow status update to propagate
            
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            generator = TravelItineraryGenerator()
            
            # Step 2: Load data
            notes = generator.load_place_notes(generation_tasks[task_id]['jsonl_path'])
            photos = generator.load_photos(generation_tasks[task_id]['photos_dir'])
            generation_tasks[task_id]['steps_completed'] = 1
            
            # Step 3: Generate captions
            update_status(GenerationStatus.GENERATING_CAPTIONS, 
                         f"Generating AI captions for {len(photos)} photos...", 25)
            
            photos = loop.run_until_complete(generator.generate_captions(photos))
            generation_tasks[task_id]['steps_completed'] = 2
            
            # Step 4: Process images
            update_status(GenerationStatus.PROCESSING_IMAGES, 
                         "Optimizing images for PDF...", 40)
            
            photos = generator.resize_images(photos)
            generation_tasks[task_id]['steps_completed'] = 3
            
            # Step 5: Generate content
            update_status(GenerationStatus.GENERATING_CONTENT, 
                         "Creating itinerary content with AI...", 60)
            
            itinerary = loop.run_until_complete(
                generator.generate_itinerary_content(destination, duration, notes, photos)
            )
            generation_tasks[task_id]['steps_completed'] = 4
            
            # Step 6: Create PDF - ONLY if all content is ready
            update_status(GenerationStatus.CREATING_PDF, 
                         "Generating professional PDF...", 80)
            
            # Validate that we have actual content before creating PDF
            if not itinerary.get('overview') or len(itinerary.get('days', [])) == 0:
                raise Exception("Generated content is incomplete - missing overview or daily content")
            
            output_path = Config.OUTPUT_DIR / f"{destination.replace(' ', '_').replace(',', '')}_{task_id[:8]}.pdf"
            generator.create_styled_pdf(itinerary, str(output_path))
            generation_tasks[task_id]['steps_completed'] = 5
            
            # Step 7: Complete
            update_status(GenerationStatus.COMPLETED, "Itinerary completed successfully!", 100)
            generation_tasks[task_id].update({
                'output_path': str(output_path),
                'completed_at': datetime.now().isoformat(),
                'steps_completed': 6,
                'itinerary_preview': {
                    'destination': itinerary['destination'],
                    'duration': itinerary['duration'],
                    'overview_preview': itinerary['overview'][:200] + "..." if len(itinerary['overview']) > 200 else itinerary['overview'],
                    'days_count': len(itinerary['days']),
                    'photos_count': len([p for p in photos if p.caption])
                }
            })
            
            # Cleanup temp files
            generator.cleanup_temp_files(photos)
            
        except Exception as e:
            logger.error(f"Generation failed for task {task_id}: {e}")
            update_status(GenerationStatus.FAILED, f"Generation failed: {str(e)}", 0)
            generation_tasks[task_id].update({
                'error': str(e),
                'failed_at': datetime.now().isoformat()
            })
    
    # Start background thread
    thread = threading.Thread(target=run_generation)
    thread.daemon = True
    thread.start()
    
    return jsonify({
        'status': 'started', 
        'task_id': task_id,
        'message': 'Generation started. Please wait for completion before downloading.'
    })

@app.route('/download/<task_id>')
def download_pdf(task_id):
    """Download generated PDF - only if actually completed"""
    if task_id not in generation_tasks:
        flash('Invalid task ID', 'error')
        return redirect(url_for('index'))
    
    task_info = generation_tasks[task_id]
    
    # Strict validation before allowing download
    if task_info['status'] != GenerationStatus.COMPLETED:
        flash(f'PDF not ready for download. Current status: {task_info["status"]}', 'warning')
        return redirect(url_for('configure_generation', task_id=task_id))
    
    if 'output_path' not in task_info:
        flash('PDF output path not found', 'error')
        return redirect(url_for('configure_generation', task_id=task_id))
    
    output_path = task_info['output_path']
    if not os.path.exists(output_path):
        flash('PDF file not found on server', 'error')
        return redirect(url_for('configure_generation', task_id=task_id))
    
    # Additional validation: check if PDF has actual content
    try:
        file_size = os.path.getsize(output_path)
        if file_size < 50000:  # Less than 50KB suggests incomplete PDF
            flash('Generated PDF appears to be incomplete. Please try regenerating.', 'error')
            return redirect(url_for('configure_generation', task_id=task_id))
    except Exception as e:
        flash('Error validating PDF file', 'error')
        return redirect(url_for('configure_generation', task_id=task_id))
    
    return send_file(
        output_path,
        as_attachment=True,
        download_name=f"{task_info['destination'].replace(' ', '_')}_itinerary.pdf"
    )

# Enhanced status endpoint with detailed progress
@app.route('/status/<task_id>')
def get_status(task_id):
    """Get detailed generation status with progress information"""
    if task_id not in generation_tasks:
        return jsonify({'error': 'Invalid task ID'}), 404
    
    task_info = generation_tasks[task_id]
    
    # Calculate progress percentage
    if task_info.get('total_steps', 0) > 0:
        progress_percent = (task_info.get('steps_completed', 0) / task_info['total_steps']) * 100
        task_info['progress_percent'] = min(progress_percent, 100)
    
    # Add estimated time remaining (rough estimate)
    if task_info['status'] in [GenerationStatus.GENERATING_CAPTIONS, GenerationStatus.GENERATING_CONTENT]:
        task_info['estimated_remaining'] = "2-4 minutes"
    elif task_info['status'] == GenerationStatus.CREATING_PDF:
        task_info['estimated_remaining'] = "30 seconds"
    elif task_info['status'] == GenerationStatus.COMPLETED:
        task_info['estimated_remaining'] = "Ready now!"
    
    return jsonify(task_info)

# Improved configure template with better status display
configure_template_improved = """{% extends "base.html" %}

{% block content %}
<div class="container py-5">
    <div class="row justify-content-center">
        <div class="col-lg-8">
            <h2 class="text-center mb-4">Configure Your Itinerary</h2>
            
            <div class="card mb-4">
                <div class="card-body">
                    <h6>Upload Summary</h6>
                    <p><strong>Photos:</strong> {{ task_info.photos_count }} files</p>
                    <p><strong>Status:</strong> {{ task_info.status|title }}</p>
                </div>
            </div>

            <form id="configForm">
                <div class="card mb-4">
                    <div class="card-header">
                        <h5>Basic Information</h5>
                    </div>
                    <div class="card-body">
                        <div class="mb-3">
                            <label class="form-label">Destination</label>
                            <input type="text" name="destination" class="form-control" 
                                   placeholder="e.g., Santorini, Greece" required>
                        </div>
                        <div class="mb-3">
                            <label class="form-label">Duration (days)</label>
                            <input type="number" name="duration" class="form-control" 
                                   min="1" max="30" value="3" required>
                        </div>
                        <div class="mb-3">
                            <label class="form-label">Travel Style</label>
                            <select name="style" class="form-select">
                                <option value="balanced">Balanced</option>
                                <option value="adventurous">Adventurous</option>
                                <option value="cultural">Cultural Focus</option>
                                <option value="relaxed">Relaxed Pace</option>
                            </select>
                        </div>
                    </div>
                </div>

                <div class="card mb-4">
                    <div class="card-header">
                        <h5>Content Options</h5>
                    </div>
                    <div class="card-body">
                        <div class="form-check mb-2">
                            <input type="checkbox" name="include_history" class="form-check-input" checked>
                            <label class="form-check-label">Include Historical Context</label>
                        </div>
                        <div class="form-check mb-2">
                            <input type="checkbox" name="include_culture" class="form-check-input" checked>
                            <label class="form-check-label">Include Cultural Insights</label>
                        </div>
                        <div class="form-check mb-2">
                            <input type="checkbox" name="include_tips" class="form-check-input" checked>
                            <label class="form-check-label">Include Insider Tips</label>
                        </div>
                    </div>
                </div>

                <div class="text-center">
                    <button type="submit" class="btn btn-success btn-lg" id="generateBtn">
                        <i class="fas fa-magic"></i> Generate Itinerary
                    </button>
                </div>
            </form>

            <!-- Enhanced status display -->
            <div id="generationStatus" class="card mt-4" style="display: none;">
                <div class="card-body">
                    <div class="text-center mb-3">
                        <div class="spinner-border text-primary" role="status" id="spinner">
                            <span class="visually-hidden">Loading...</span>
                        </div>
                        <h5 class="mt-3" id="statusTitle">Generating Your Itinerary</h5>
                    </div>
                    
                    <!-- Progress bar -->
                    <div class="progress mb-3" style="height: 20px;">
                        <div class="progress-bar progress-bar-striped progress-bar-animated" 
                             id="progressBar" role="progressbar" style="width: 0%">
                            <span id="progressText">0%</span>
                        </div>
                    </div>
                    
                    <!-- Current step -->
                    <p class="text-center mb-2" id="currentStep">Initializing...</p>
                    <p class="text-center text-muted small" id="timeEstimate"></p>
                    
                    <!-- Steps completed -->
                    <div class="row text-center mt-4" id="stepsDisplay">
                        <div class="col-2">
                            <i class="fas fa-upload step-icon" id="step1"></i>
                            <small class="d-block">Upload</small>
                        </div>
                        <div class="col-2">
                            <i class="fas fa-image step-icon" id="step2"></i>
                            <small class="d-block">Captions</small>
                        </div>
                        <div class="col-2">
                            <i class="fas fa-compress step-icon" id="step3"></i>
                            <small class="d-block">Images</small>
                        </div>
                        <div class="col-2">
                            <i class="fas fa-brain step-icon" id="step4"></i>
                            <small class="d-block">Content</small>
                        </div>
                        <div class="col-2">
                            <i class="fas fa-file-pdf step-icon" id="step5"></i>
                            <small class="d-block">PDF</small>
                        </div>
                        <div class="col-2">
                            <i class="fas fa-check-circle step-icon" id="step6"></i>
                            <small class="d-block">Done</small>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Results display -->
            <div id="resultsDisplay" class="card mt-4" style="display: none;">
                <div class="card-body text-center">
                    <div class="alert alert-success">
                        <h4><i class="fas fa-check-circle"></i> Generation Complete!</h4>
                        <p>Your professional travel itinerary has been generated successfully.</p>
                        <div id="previewInfo" class="mb-3"></div>
                        <a href="/download/{{ task_id }}" class="btn btn-primary btn-lg me-3" id="downloadBtn">
                            <i class="fas fa-download"></i> Download PDF
                        </a>
                        <button class="btn btn-outline-secondary" onclick="startNewItinerary()">
                            <i class="fas fa-plus"></i> Create Another
                        </button>
                    </div>
                </div>
            </div>
        </div>
    </div>
</div>

<style>
.step-icon {
    font-size: 1.5em;
    color: #ddd;
    transition: all 0.3s ease;
}
.step-icon.completed {
    color: #28a745;
}
.step-icon.active {
    color: #007bff;
    animation: pulse 1s infinite;
}
@keyframes pulse {
    0% { transform: scale(1); }
    50% { transform: scale(1.1); }
    100% { transform: scale(1); }
}
</style>
{% endblock %}

{% block scripts %}
<script>
document.getElementById('configForm').addEventListener('submit', function(e) {
    e.preventDefault();
    
    const formData = new FormData(this);
    const statusDiv = document.getElementById('generationStatus');
    const resultsDiv = document.getElementById('resultsDisplay');
    
    // Show status, hide form and results
    statusDiv.style.display = 'block';
    resultsDiv.style.display = 'none';
    this.style.display = 'none';
    
    // Reset progress
    updateProgress(0, 'Starting generation...');
    
    fetch('{{ url_for("start_generation", task_id=task_id) }}', {
        method: 'POST',
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        if (data.status === 'started') {
            pollStatus('{{ task_id }}');
        } else {
            showError('Error starting generation: ' + (data.error || 'Unknown error'));
        }
    })
    .catch(error => {
        showError('Network error: ' + error.message);
    });
});

function pollStatus(taskId) {
    const poll = () => {
        fetch(`/status/${taskId}`)
        .then(response => response.json())
        .then(data => {
            console.log('Status update:', data);
            
            if (data.status === 'completed') {
                showResults(data);
            } else if (data.status === 'failed') {
                showError('Generation failed: ' + data.error);
            } else {
                // Update progress display
                updateProgress(
                    data.progress_percent || 0, 
                    data.current_step || 'Processing...',
                    data.estimated_remaining || '',
                    data.steps_completed || 0
                );
                
                // Continue polling
                setTimeout(poll, 2000);
            }
        })
        .catch(error => {
            console.error('Status check failed:', error);
            setTimeout(poll, 5000); // Retry after longer delay
        });
    };
    
    poll();
}

function updateProgress(percent, step, timeEstimate = '', stepsCompleted = 0) {
    const progressBar = document.getElementById('progressBar');
    const progressText = document.getElementById('progressText');
    const currentStep = document.getElementById('currentStep');
    const timeEstimateEl = document.getElementById('timeEstimate');
    
    progressBar.style.width = percent + '%';
    progressText.textContent = Math.round(percent) + '%';
    currentStep.textContent = step;
    timeEstimateEl.textContent = timeEstimate ? `Estimated time remaining: ${timeEstimate}` : '';
    
    // Update step indicators
    for (let i = 1; i <= 6; i++) {
        const stepIcon = document.getElementById(`step${i}`);
        stepIcon.classList.remove('completed', 'active');
        
        if (i <= stepsCompleted) {
            stepIcon.classList.add('completed');
        } else if (i === stepsCompleted + 1) {
            stepIcon.classList.add('active');
        }
    }
}

function showResults(data) {
    const statusDiv = document.getElementById('generationStatus');
    const resultsDiv = document.getElementById('resultsDisplay');
    const spinner = document.getElementById('spinner');
    const previewInfo = document.getElementById('previewInfo');
    
    // Hide spinner and status
    spinner.style.display = 'none';
    statusDiv.style.display = 'none';
    
    // Show results
    resultsDiv.style.display = 'block';
    
    // Show preview info if available
    if (data.itinerary_preview) {
        const preview = data.itinerary_preview;
        previewInfo.innerHTML = `
            <div class="row text-start">
                <div class="col-md-6">
                    <small><strong>Destination:</strong> ${preview.destination}</small><br>
                    <small><strong>Duration:</strong> ${preview.duration}</small>
                </div>
                <div class="col-md-6">
                    <small><strong>Days planned:</strong> ${preview.days_count}</small><br>
                    <small><strong>Photos included:</strong> ${preview.photos_count}</small>
                </div>
            </div>
            <hr>
            <small class="text-muted">${preview.overview_preview}</small>
        `;
    }
}

function showError(message) {
    const statusDiv = document.getElementById('generationStatus');
    const spinner = document.getElementById('spinner');
    
    spinner.style.display = 'none';
    statusDiv.innerHTML = `
        <div class="card-body text-center">
            <div class="alert alert-danger">
                <h5>Generation Failed</h5>
                <p>${message}</p>
                <button class="btn btn-outline-danger" onclick="location.reload()">
                    <i class="fas fa-redo"></i> Try Again
                </button>
            </div>
        </div>
    `;
}

function startNewItinerary() {
    window.location.href = '{{ url_for("index") }}';
}
</script>
{% endblock %}"""

# Save the improved template
def save_improved_template():
    templates_dir = Path('templates')
    templates_dir.mkdir(exist_ok=True)
    (templates_dir / 'configure.html').write_text(configure_template_improved)

if __name__ == "__main__":
    save_improved_template()
    # Run Flask app
    app.run(debug=True, host='0.0.0.0', port=5000)
    print("Fixed PDF generation system with proper status handling!")