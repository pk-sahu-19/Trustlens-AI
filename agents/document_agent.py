from tools.pdf_extractor import extract_text_from_pdf


def analyse_document(file_path):
    """
    Read a PDF and return its extracted text.
    """

    document_text = extract_text_from_pdf(file_path)

    if not document_text.strip():
        return {
            "status": "error",
            "message": "No readable text found in the PDF."
        }

    return {
        "status": "success",
        "document_text": document_text,
        "character_count": len(document_text)
    }