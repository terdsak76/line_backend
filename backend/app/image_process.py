import cv2
import pytesseract

pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
# Load image
img = cv2.imread('digits.jpg')


# 1. Convert to grayscale
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

# 2. Apply thresholding to make the numbers pop out clearly
thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]

# 3. Configure Tesseract to look ONLY for digits (0-9)
# custom_config = r'--psm 6 outputbase digits'
# extracted_text = pytesseract.image_to_string(thresh, config=custom_config)

# 3. Configure Tesseract to look ONLY for A-Z and digits (0-9)
extracted_text = pytesseract.image_to_string(img, config='--psm 6 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789')

print("Extracted Numbers:")
print(extracted_text)
