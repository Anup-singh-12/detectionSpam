import os
import uuid
from flask import Flask, request, jsonify, redirect, send_from_directory
from werkzeug.utils import secure_filename

# Attempt to load environment variables from a local .env file
dotenv_loaded = False
try:
    from dotenv import load_dotenv
    load_dotenv()
    dotenv_loaded = True
except ImportError:
    pass

if not dotenv_loaded and os.path.exists(".env"):
    try:
        with open(".env", "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, val = line.split("=", 1)
                    # Strip spaces and optional quotes from keys and values
                    val = val.strip().strip("'\"")
                    os.environ[key.strip()] = val
    except Exception as e:
        print(f"Error loading .env file manually: {e}")

GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "")
is_placeholder = "your-google-client-id" in GOOGLE_CLIENT_ID.lower() or "placeholder" in GOOGLE_CLIENT_ID.lower()

if not GOOGLE_CLIENT_ID or is_placeholder:
    print("\n" + "="*85)
    if is_placeholder:
        print(" WARNING: 'GOOGLE_CLIENT_ID' environment variable is set to a PLACEHOLDER value!")
    else:
        print(" WARNING: 'GOOGLE_CLIENT_ID' environment variable is missing!")
    print(" Google OAuth functionality will be disabled on the frontend.")
    print(" To enable, configure a valid GOOGLE_CLIENT_ID in a .env file.")
    print(" Refer to GOOGLE_OAUTH_SETUP.md for registration instructions.")
    print("="*85 + "\n")

from modules.text_analyzer import TextAnalyzer
from modules.url_analyzer import URLAnalyzer
from modules.image_analyzer import ImageAnalyzer
from modules.metadata_analyzer import MetadataAnalyzer

app = Flask(__name__, static_folder='static', static_url_path='')

# Configuration
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB Max Upload

# Ensure upload directory exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Initialize modules
text_analyzer = TextAnalyzer()
url_analyzer = URLAnalyzer()
image_analyzer = ImageAnalyzer(text_analyzer=text_analyzer)
metadata_analyzer = MetadataAnalyzer()

# In-memory stats tracker for the session
session_stats = {
    "processed_count": 0,
    "spam_count": 0,
    "ham_count": 0,
    "text_checks": 0,
    "url_checks": 0,
    "image_checks": 0,
    "metadata_checks": 0,
    "trigger_frequencies": {}
}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    """Serve the landing/dashboard page."""
    return app.send_static_file('index.html')

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Retrieve statistical counters for the dashboard."""
    # Count training examples
    corpus_counts = {
        "email": {"spam": text_analyzer.total_docs["email"]["spam"], "ham": text_analyzer.total_docs["email"]["ham"]},
        "sms": {"spam": text_analyzer.total_docs["sms"]["spam"], "ham": text_analyzer.total_docs["sms"]["ham"]},
        "social": {"spam": text_analyzer.total_docs["social"]["spam"], "ham": text_analyzer.total_docs["social"]["ham"]}
    }
    
    # Test OCR status by checking if Windows Media assemblies are loadable
    # We can do a quick check via a test run or just label it as available on Windows
    ocr_test = image_analyzer.extract_text_native_ocr("")
    ocr_available = not ("could not be initialized" in str(ocr_test.get("error", "")))
    
    return jsonify({
        "session": session_stats,
        "corpus": corpus_counts,
        "system": {
            "ocr_engine": "Windows.Media.Ocr (Native)" if ocr_available else "Mock Engine / Stripped Heuristics",
            "ocr_status": "Active" if ocr_available else "Degraded (Language Pack Missing)",
            "analyzers_loaded": ["text", "url", "image", "metadata"],
            "environment": "Windows / Python 3.13"
        }
    })

@app.route('/api/config', methods=['GET'])
def get_config():
    """Expose non-sensitive environment configuration variables to the frontend."""
    return jsonify({
        "google_client_id": os.environ.get("GOOGLE_CLIENT_ID", "")
    })

@app.route('/api/train', methods=['POST'])
def train_model():
    """Endpoint to submit new training data."""
    data = request.json or {}
    text = data.get("text")
    label = data.get("label")
    channel = data.get("channel", "email")
    
    if not text or not label or label not in ["spam", "ham"] or channel not in ["email", "sms", "social"]:
        return jsonify({"success": False, "error": "Invalid request parameters"}), 400
        
    success = text_analyzer.add_training_example(channel, label, text)
    if success:
        return jsonify({"success": True, "message": f"Successfully added {label} example to {channel} corpus."})
    else:
        return jsonify({"success": False, "error": "Failed to update corpus file."}), 500

@app.route('/api/classify', methods=['POST'])
def classify_message():
    """
    Unified classification endpoint. 
    Accepts text, image files, URLs, and metadata parameters.
    """
    # Parse inputs from multipart/form-data or JSON
    channel = request.form.get("channel", "email")
    text = request.form.get("text", "")
    url = request.form.get("url", "")
    
    # Metadata can be a JSON string or parsed dict
    metadata_input = request.form.get("metadata", "")
    
    # If JSON payload
    if request.is_json:
        data = request.json
        channel = data.get("channel", "email")
        text = data.get("text", "")
        url = data.get("url", "")
        metadata_input = data.get("metadata", "")

    # Handle image upload
    image_file = request.files.get("image")
    image_path = None
    
    # Core variables
    text_analysis = None
    url_analysis = None
    image_analysis = None
    metadata_analysis = None
    
    scores = []
    all_triggers = []
    
    # 1. Image Analysis
    if image_file and allowed_file(image_file.filename):
        filename = secure_filename(image_file.filename)
        # Give a unique name to avoid conflict
        unique_name = f"{uuid.uuid4()}_{filename}"
        image_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_name)
        image_file.save(image_path)
        
        # Track stat
        session_stats["image_checks"] += 1
        
        # Analyze
        image_analysis = image_analyzer.analyze(image_path)
        scores.append(image_analysis["score"])
        for trigger in image_analysis["triggers"]:
            all_triggers.append(trigger)
            
        # If image OCR extracted some text, and the main text is empty, feed OCR text into main text
        if image_analysis["ocr_text"] and not text:
            text = image_analysis["ocr_text"]

    # 2. Text Analysis
    if text and text.strip():
        session_stats["text_checks"] += 1
        text_analysis = text_analyzer.analyze(text, channel=channel)
        scores.append(text_analysis["score"])
        for trigger in text_analysis["heuristics"]["triggers"]:
            all_triggers.append(trigger)

    # 3. URL Analysis
    if url and url.strip():
        session_stats["url_checks"] += 1
        url_analysis = url_analyzer.analyze(url)
        scores.append(url_analysis["score"])
        for trigger in url_analysis["triggers"]:
            all_triggers.append(trigger)
    # Extract URLs from text and analyze them if no explicit URL is passed
    elif text and text.strip():
        extracted_urls = url_analyzer.extract_urls(text)
        if extracted_urls:
            # Analyze the first extracted URL
            session_stats["url_checks"] += 1
            url_analysis = url_analyzer.analyze(extracted_urls[0])
            scores.append(url_analysis["score"])
            for trigger in url_analysis["triggers"]:
                # Indicate this was extracted from text
                extracted_trig = trigger.copy()
                extracted_trig["description"] = f"[Extracted Link] {extracted_trig['description']}"
                all_triggers.append(extracted_trig)

    # 4. Metadata Analysis
    if metadata_input:
        session_stats["metadata_checks"] += 1
        metadata_analysis = metadata_analyzer.analyze(channel, metadata_input)
        scores.append(metadata_analysis["score"])
        for trigger in metadata_analysis["triggers"]:
            all_triggers.append(trigger)

    # Calculate unified score
    if not scores:
        # Default neutral
        combined_score = 0.0
    else:
        # Max-pooling with blend: the overall risk is heavily dominated by the most suspicious element.
        # But if multiple items are suspicious, it amplifies the confidence.
        max_score = max(scores)
        if len(scores) > 1:
            other_scores = [s for s in scores if s != max_score]
            avg_others = sum(other_scores) / len(other_scores)
            # Combine max score and average of others
            combined_score = (max_score * 0.8) + (avg_others * 0.2)
        else:
            combined_score = max_score

    combined_score = round(min(0.99, max(0.0, combined_score)), 3)
    is_spam = combined_score >= 0.45

    # Update in-memory session statistics
    session_stats["processed_count"] += 1
    if is_spam:
        session_stats["spam_count"] += 1
    else:
        session_stats["ham_count"] += 1
        
    for trigger in all_triggers:
        ttype = trigger["type"]
        session_stats["trigger_frequencies"][ttype] = session_stats["trigger_frequencies"].get(ttype, 0) + 1

    # Cleanup uploaded file if it was created
    if image_path and os.path.exists(image_path):
        try:
            os.remove(image_path)
        except Exception:
            pass

    # Create detailed response breakdown
    return jsonify({
        "score": combined_score,
        "is_spam": is_spam,
        "channel": channel,
        "triggers": all_triggers,
        "details": {
            "text": text_analysis,
            "url": url_analysis,
            "image": image_analysis,
            "metadata": metadata_analysis
        },
        "explanation": get_unified_explanation(is_spam, text_analysis, url_analysis, image_analysis, metadata_analysis)
    })

def get_unified_explanation(is_spam, text_an, url_an, img_an, meta_an):
    """Generate a clean unified description of the classification decision."""
    if not is_spam:
        return "The message has been classified as clean (ham). All evaluated channels represent standard communication markers."
        
    factors = []
    if text_an and text_an["is_spam"]:
        factors.append("suspicious text keywords or language structure")
    if url_an and url_an["is_spam"]:
        factors.append("malicious or spoofed hyperlinks")
    if img_an and img_an["is_spam"]:
        factors.append("spam text inside image content or visual heuristics")
    if meta_an and meta_an["is_spam"]:
        factors.append("anomalous sender authentication or account statistics")
        
    if not factors:
        return "Classified as spam due to marginal indicators across multiple signals."
        
    return f"Classified as spam due to: {', '.join(factors)}."

if __name__ == '__main__':
    # Running on 5000 by default
    print("Starting Intelligent Spam Detection Server...")
    app.run(debug=True, host='127.0.0.1', port=5000)
