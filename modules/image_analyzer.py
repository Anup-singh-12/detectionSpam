import os
import subprocess
import tempfile
from PIL import Image, ImageStat
from PIL.ExifTags import TAGS

class ImageAnalyzer:
    def __init__(self, text_analyzer=None):
        self.text_analyzer = text_analyzer

    def extract_text_native_ocr(self, image_path):
        """Use native Windows Media OCR via PowerShell to extract text from the image."""
        if not os.path.exists(image_path):
            return {"text": "", "success": False, "error": "Image file not found"}

        # Resolve path to absolute windows path with double backslashes for PowerShell
        abs_path = os.path.abspath(image_path).replace('/', '\\')
        
        # We will write a temp powershell script to run OCR
        ps_script = f"""
$ErrorActionPreference = "Stop"
try {{
    [System.Reflection.Assembly]::LoadWithPartialName("System.Drawing") | Out-Null
    [void][Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
    
    $imagePath = "{abs_path}"
    if (-not (Test-Path $imagePath)) {{
        Write-Output "ERROR: File not found"
        exit
    }}
    
    $bitmap = [System.Drawing.Bitmap]::FromFile($imagePath)
    $memoryStream = New-Object System.IO.MemoryStream
    $bitmap.Save($memoryStream, [System.Drawing.Imaging.ImageFormat]::Png)
    $bitmap.Dispose()
    $memoryStream.Position = 0
    
    $randomAccessStream = [Windows.Storage.Streams.RandomAccessStream]::CreateFromStream($memoryStream)
    $ocrEngine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
    if ($ocrEngine -eq $null) {{
        Write-Output "ERROR: OCR engine could not be initialized"
        exit
    }}
    
    $bitmapDecoder = [Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($randomAccessStream).AsTask().Result
    $softwareBitmap = $bitmapDecoder.GetSoftwareBitmapAsync().AsTask().Result
    $ocrResult = $ocrEngine.RecognizeAsync($softwareBitmap).AsTask().Result
    
    Write-Output $ocrResult.Text
}} catch {{
    Write-Output "ERROR: $_"
}}
"""
        temp_ps_file = None
        try:
            # Create a temp .ps1 file
            with tempfile.NamedTemporaryFile(suffix='.ps1', delete=False, mode='w', encoding='utf-8') as f:
                f.write(ps_script)
                temp_ps_file = f.name
                
            # Run PowerShell
            cmd = ["powershell.exe", "-ExecutionPolicy", "Bypass", "-File", temp_ps_file]
            result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=10)
            
            output = result.stdout.strip()
            if output.startswith("ERROR:") or result.returncode != 0:
                error_msg = output if output.startswith("ERROR:") else result.stderr.strip()
                return {"text": "", "success": False, "error": error_msg}
                
            return {"text": output, "success": True, "error": None}
        except Exception as e:
            return {"text": "", "success": False, "error": str(e)}
        finally:
            # Clean up temp file
            if temp_ps_file and os.path.exists(temp_ps_file):
                try:
                    os.remove(temp_ps_file)
                except:
                    pass

    def check_metadata(self, image):
        """Extract metadata/EXIF to check for anomalies."""
        metadata = {}
        has_exif = False
        exif_raw = None
        
        try:
            exif_raw = image._getexif()
        except Exception:
            pass
            
        if exif_raw:
            has_exif = True
            for tag_id, value in exif_raw.items():
                tag = TAGS.get(tag_id, tag_id)
                # Convert bytes to string for JSON serialization
                if isinstance(value, bytes):
                    try:
                        value = value.decode('utf-8', errors='ignore')
                    except:
                        value = str(value)
                metadata[str(tag)] = str(value)
                
        # Heuristics on EXIF:
        # 1. Spam images are frequently screenshots or downloaded web assets, hence EXIF is missing.
        # 2. If EXIF has software like "Photoshop" or "Canva" but lacks camera/location details, it's designer content.
        triggers = []
        risk_score = 0.0
        
        if not has_exif:
            # High-volume spammers strip EXIF to save bytes, but normal screenshots do too.
            # We don't penalize too heavily, but it's a minor flag.
            trigger_score = 0.05
            risk_score += trigger_score
            triggers.append({
                "type": "METADATA_STRIPPED",
                "description": "Image contains no EXIF metadata (typical of optimized web spam)",
                "weight": trigger_score
            })
        else:
            software = metadata.get("Software", "").lower()
            if "canva" in software or "photoshop" in software or "illustrator" in software:
                trigger_score = 0.1
                risk_score += trigger_score
                triggers.append({
                    "type": "GRAPHICS_SOFTWARE_USED",
                    "description": f"Image generated/edited with design software ({metadata.get('Software')})",
                    "weight": trigger_score
                })
                
        return {
            "metadata": metadata,
            "has_exif": has_exif,
            "risk_score": risk_score,
            "triggers": triggers
        }

    def check_visual_heuristics(self, image_path, image):
        """Perform visual checks: aspect ratio, file size relative to resolution, color entropy."""
        width, height = image.size
        file_size_bytes = os.path.getsize(image_path)
        
        triggers = []
        risk_score = 0.0
        
        # 1. Bytes per Pixel (Compression check)
        # Highly compressed low-quality JPEGs used in bulk campaigns have very low bytes per pixel.
        bytes_per_pixel = file_size_bytes / (width * height)
        
        # If it's JPEG/PNG and highly compressed
        if bytes_per_pixel < 0.12 and file_size_bytes > 5000:
            trigger_score = 0.15
            risk_score += trigger_score
            triggers.append({
                "type": "HIGH_COMPRESSION",
                "description": f"Extremely low image quality/high compression ({bytes_per_pixel:.3f} bytes/px), common in mass-forwarded media",
                "weight": trigger_score
            })
            
        # 2. Aspect Ratio / Dimension Checks
        aspect_ratio = width / height
        # Spam banners or flyers are often tall card designs (e.g., 0.5 to 0.8) or long horizontal banners (e.g., > 2.5)
        if 0.4 <= aspect_ratio <= 0.75:
            trigger_score = 0.08
            risk_score += trigger_score
            triggers.append({
                "type": "FLYER_ASPECT_RATIO",
                "description": f"Aspect ratio ({aspect_ratio:.2f}) matches vertical flyer/coupon dimensions",
                "weight": trigger_score
            })
        elif aspect_ratio >= 3.0:
            trigger_score = 0.1
            risk_score += trigger_score
            triggers.append({
                "type": "BANNER_ASPECT_RATIO",
                "description": f"Aspect ratio ({aspect_ratio:.2f}) matches promo banner dimensions",
                "weight": trigger_score
            })

        # 3. Visual Color Entropy
        # Spam images with solid background colors and stark text have low color variance.
        # We calculate standard deviation of pixel values.
        try:
            stat = ImageStat.Stat(image)
            # stat.stddev returns a list of standard deviations for each band (R, G, B)
            # Low standard deviation (e.g., < 40 across channels) means the image has very uniform colors (flats)
            avg_stddev = sum(stat.stddev) / len(stat.stddev)
            if avg_stddev < 45.0:
                trigger_score = 0.15
                risk_score += trigger_score
                triggers.append({
                    "type": "LOW_COLOR_VARIANCE",
                    "description": f"Low color variance ({avg_stddev:.1f} stddev), typical of digital templates rather than photos",
                    "weight": trigger_score
                })
        except Exception:
            pass
            
        return {
            "width": width,
            "height": height,
            "file_size": file_size_bytes,
            "bytes_per_pixel": round(bytes_per_pixel, 3),
            "risk_score": risk_score,
            "triggers": triggers
        }

    def analyze(self, image_path):
        """Run full visual, metadata, and OCR analysis on the image."""
        if not os.path.exists(image_path):
            return {
                "score": 0.0,
                "is_spam": False,
                "ocr_text": "",
                "ocr_status": "file_not_found",
                "explanation": "Image file not found."
            }
            
        try:
            image = Image.open(image_path)
        except Exception as e:
            return {
                "score": 0.0,
                "is_spam": False,
                "ocr_text": "",
                "ocr_status": "invalid_format",
                "explanation": f"Failed to parse image file: {e}"
            }
            
        # 1. Analyze metadata & visual indicators
        meta_res = self.check_metadata(image)
        visual_res = self.check_visual_heuristics(image_path, image)
        
        # 2. Run OCR to extract text
        ocr_res = self.extract_text_native_ocr(image_path)
        ocr_text = ocr_res["text"]
        ocr_success = ocr_res["success"]
        ocr_error = ocr_res["error"]
        
        # 3. Analyze OCR text using TextAnalyzer
        text_score = 0.0
        text_analysis = None
        
        if ocr_success and ocr_text.strip():
            if self.text_analyzer:
                # Analyze OCR text under "social" channel context as a middleground for general images
                text_analysis = self.text_analyzer.analyze(ocr_text, channel="social")
                text_score = text_analysis["score"]
            else:
                # Fallback simple keyword check if text_analyzer is missing
                text_score = 0.5 if "free" in ocr_text.lower() or "win" in ocr_text.lower() else 0.0
        
        # 4. Compute combined score
        # Text OCR is the primary driver of spam indicator inside images (65% weight)
        # Visual heuristics and metadata indicators make up the remaining 35% weight
        heuristic_score = meta_res["risk_score"] + visual_res["risk_score"]
        heuristic_score = min(0.99, heuristic_score)
        
        if ocr_text.strip():
            combined_score = (text_score * 0.7) + (heuristic_score * 0.3)
        else:
            # If no text is detected (e.g. standard photo), visual checks are low but score remains low
            combined_score = heuristic_score * 0.5
            
        combined_score = min(0.99, combined_score)
        is_spam = combined_score >= 0.45
        
        # Compile all triggers
        all_triggers = []
        for t in meta_res["triggers"]:
            all_triggers.append(t)
        for t in visual_res["triggers"]:
            all_triggers.append(t)
        if text_analysis and text_analysis["heuristics"]["triggers"]:
            for t in text_analysis["heuristics"]["triggers"]:
                # Modify type to indicate it came from OCR
                ocr_trigger = t.copy()
                ocr_trigger["type"] = "OCR_" + ocr_trigger["type"]
                ocr_trigger["description"] = f"OCR: {ocr_trigger['description']}"
                all_triggers.append(ocr_trigger)
                
        # Setup explanation
        if is_spam:
            if text_score > 0.6:
                explanation = "Image contains high-risk text matching known spam or phishing templates."
            elif heuristic_score > 0.35:
                explanation = "Image matches multiple structural and visual templates used in automated spam flyers/banners."
            else:
                explanation = "Classified as spam due to combined text keywords and visual heuristics."
        else:
            if not ocr_text.strip():
                explanation = "No text detected in the image, and visual features indicate a standard photo/asset."
            else:
                explanation = "Text detected in the image shows normal (ham) communication patterns."
                
        return {
            "score": round(combined_score, 3),
            "is_spam": is_spam,
            "ocr_status": "success" if ocr_success else f"failed: {ocr_error}",
            "ocr_text": ocr_text,
            "dimensions": f"{image.size[0]}x{image.size[1]}",
            "file_size": visual_res["file_size"],
            "triggers": all_triggers,
            "explanation": explanation
        }

if __name__ == "__main__":
    # Test
    from text_analyzer import TextAnalyzer
    ta = TextAnalyzer()
    ia = ImageAnalyzer(text_analyzer=ta)
    # Give it a path if testing
    res = ia.analyze("test.png")
    print(res)
