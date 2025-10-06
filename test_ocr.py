from paddleocr import PaddleOCR
import sys
import os
import traceback

print("="*60)
print("PaddleOCR Test Script")
print("="*60)

# Check if image file exists
image_file = 'UC-3dc48a76-c69d-4dbe-9b62-586930a5efce.jpg'

if not os.path.exists(image_file):
    print(f"❌ Error: Image file '{image_file}' not found!")
    sys.exit(1)

print(f"\n✓ Image file found: {image_file}")
print(f"  Size: {os.path.getsize(image_file):,} bytes")

print("\nInitializing PaddleOCR...")
# Use the recommended parameters for current PaddleOCR version
ocr = PaddleOCR(use_gpu=False, lang='en', use_angle_cls=False, det=True, rec=True)
print("✓ PaddleOCR initialized\n")

print("Running OCR...")
try:
    # Call the OCR method directly
    result = ocr.ocr(image_file, cls=False)
    print(f"✓ OCR completed")
    print(f"  Result type: {type(result)}")
    print(f"  Result structure: {result[:2] if result else 'Empty'}")
    
    if not result or len(result) == 0 or not result[0]:
        print("\n❌ No text detected in image")
        sys.exit(1)
    
    text_regions = result[0]
    print(f"\n{'='*60}")
    print(f"✓ Found {len(text_regions)} text regions:")
    print(f"{'='*60}\n")
    
    texts = []
    for idx, line in enumerate(text_regions, 1):
        if idx == 1:
            print(f"[DEBUG] First detection: {line}")
            
        try:
            # Standard PaddleOCR format: [[[x1,y1],[x2,y2],...], (text, confidence)]
            box = line[0]
            text, confidence = line[1]
            texts.append(text)
            print(f"{idx:2d}. [{confidence*100:5.1f}%] {text}")
        except Exception as e:
            print(f"[ERROR] Line {idx}: {str(e)}")
            continue
    
    # Print full text
    full_text = " ".join(texts)
    print(f"\n{'='*60}")
    print(f"Full extracted text ({len(full_text)} chars):")
    print(f"{'='*60}")
    print(full_text)
    print(f"\n✓ OCR TEST PASSED!")
    
except Exception as e:
    print(f"\n❌ OCR Error: {str(e)}")
    traceback.print_exc()
    sys.exit(1)
