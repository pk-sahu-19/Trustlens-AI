import pymupdf


def extract_text_from_pdf(file_path):
    """Extract text from a PDF document."""

    document = pymupdf.open(file_path)
    extracted_text = ""

    for page_number, page in enumerate(document, start=1):
        extracted_text += f"\n--- Page {page_number} ---\n"
        extracted_text += page.get_text()

    document.close()

    return extracted_text