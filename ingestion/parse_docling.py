import html
from pathlib import Path

from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.document_converter import DocumentConverter, PdfFormatOption

PAGE_OFFSET = 15
LAST_PAGE = 40

FIRST_PDF_PAGE = PAGE_OFFSET + 1          # 16
LAST_PDF_PAGE = PAGE_OFFSET + LAST_PAGE   # 55

options = PdfPipelineOptions()
options.do_ocr = False
options.do_table_structure = True

converter = DocumentConverter(
    format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=options)}
)

project_dir = Path(__file__).parent.parent
file_path = project_dir / "docs" / "Sexual_Harassment_Women_at_Workplace.pdf"

result = converter.convert(file_path, page_range=(FIRST_PDF_PAGE, LAST_PDF_PAGE))
doc = result.document

blocks = []
for pdf_page in range(FIRST_PDF_PAGE, LAST_PDF_PAGE + 1):
    printed = pdf_page - PAGE_OFFSET
    text = doc.export_to_markdown(page_no=pdf_page, image_placeholder="")
    text = html.unescape(text) # turns &amp; back into &
    block = f"<!-- page: {printed} -->\n{text}"       # keeps the page for citations
    blocks.append(block)

md_text = "\n\n".join(blocks)
dest_path = project_dir / "knowledge" / "posh_handbook" / "v1.md"
dest_path.parent.mkdir(parents=True, exist_ok=True)
dest_path.write_text(md_text, encoding="utf-8")
