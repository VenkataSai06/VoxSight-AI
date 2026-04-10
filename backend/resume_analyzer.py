import PyPDF2
import io

def parse_resume(file_stream):
    """
    NLP module to extract structured or unstructured text from resumes.
    """
    try:
        reader = PyPDF2.PdfReader(file_stream)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text.strip()
    except Exception as e:
        print(f"Resume Parsing Error: {e}")
        return ""
