from agents.document_agent import analyze_document

pdf_path = "data/sample_documents/sample.pdf"

result = analyze_document(pdf_path)

print("STATUS:", result["status"])

if result["status"] == "success":
    print("CHARACTERS:", result["character_count"])
    print("DOCUMENT TEXT:")
    print(result["document_text"])
else:
    print(result["message"])