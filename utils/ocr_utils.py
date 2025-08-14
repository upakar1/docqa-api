# utils/ocr_utils.py

import pytesseract

def run_ocr_on_image(img, page_num=1, y_offset=0):
    data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
    ocr_results = []
    for i in range(len(data["text"])):
        text = data["text"][i].strip()
        if text:
            ocr_results.append({
                "page": page_num,
                "text": text,
                "x0": data["left"][i],
                "y0": data["top"][i] + y_offset,  # relative to document top
                "width": data["width"][i],
                "height": data["height"][i]
            })
    return ocr_results
