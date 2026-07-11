from docx2pdf import convert
import sys
from pathlib import Path

def convert_docx_to_pdf(input_file, output_file=None):
    input_path = Path(input_file).resolve()

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    if input_path.suffix.lower() != ".docx":
        raise ValueError("Input file must be a .docx file")

    if output_file:
        output_path = Path(output_file).resolve()
    else:
        output_path = input_path.with_suffix(".pdf")

    convert(str(input_path), str(output_path))
    print(f"PDF created: {output_path}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python doc_pdf.py input.docx [output.pdf]")
        sys.exit(1)

    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None

    convert_docx_to_pdf(input_file, output_file)