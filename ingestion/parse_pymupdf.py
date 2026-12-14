import re

import pymupdf
from pathlib import Path 

project_dir = Path(__file__).parent.parent

file_path = project_dir / "docs" / "Sexual_Harassment_Women_at_Workplace.pdf"

doc = pymupdf.open(file_path)

pages = doc.to_markdown(page_chunks=True, header=False, footer=False)

PICTURE = r"<!-- Start of picture text -->.*?<!-- End of picture text -->"
HEADER = r"^\s*Handbook on Sexual Harassment of Women at Workplace\s*$"
PAGE_OFFSET = 15
LAST_PAGE = 40

def clean(text) -> str:
    text = re.sub(PICTURE, "", text, flags=re.DOTALL)
    text = re.sub(HEADER, "", text, flags=re.MULTILINE)
    text = text.replace("Handbook on Sexual Harassment of Women at Workplace", "")
    text = re.sub(r"\n{3,}", "\n\n", text).strip()    # 3+ newlines become 1 blank line
    return text


blocks = []

for page in pages:
    text = page["text"]
    printed = page["metadata"]["page_number"] - PAGE_OFFSET
    if printed < 1 or printed > LAST_PAGE:
        continue

    text=clean(text)
    block = f"<!-- page: {printed} -->\n{text}"       # keeps the page for citations
    blocks.append(block)

md_text = "\n\n".join(blocks)

dest_path = project_dir / "knowledge" / "posh_handbook" / "v1_pymupdf.md"

dest_path.parent.mkdir(parents=True, exist_ok=True)
dest_path.write_text(md_text, encoding="utf-8")
