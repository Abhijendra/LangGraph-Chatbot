import re
import tiktoken
from pathlib import Path

MAX_TOKENS = 400
OVERLAP_TOKENS = 60      # about 15%

PAGE = re.compile(r"<!-- page: (\d+) -->")
SECTION = re.compile(r"^## (\d+\.\d+(?:\.\d+)?(?: [AB]\.)?)\s+")
CHAPTERS = {
    "Introduction", "Workplace Sexual Harassment- What Is It?",
    "Prevention and Prohibition", "Redress", "Monitoring",
    "Global Norms and Good Practices",
}

encoder = tiktoken.get_encoding("cl100k_base")   # tokenizer of text-embedding-3-small

def count_tokens(text):
    return len(encoder.encode(text))

def pack(paragraphs):
    """paragraphs = [(1, "first paragraph..."), (1, "second paragraph..."), (2, "third paragraph...")]"""
    current = []
    for page, para in paragraphs:
        size = sum(count_tokens(p) for _, p in current)
        if current and size + count_tokens(para) > MAX_TOKENS:
            yield current
            last = current[-1]
            current = [last] if count_tokens(last[1]) <= OVERLAP_TOKENS else []
        current.append((page, para))
    if current:
        yield current

def read_paragraphs(lines):
    paragraphs = []
    buffer = []
    page = None

    def save_current_paragraph(buffer):
        if buffer:
            text = "\n".join(buffer)
            paragraphs.append((page, text))
            buffer.clear()

    for line in lines:
        match = PAGE.match(line)
        if match:
            save_current_paragraph(buffer)
            page = int(match[1]) # match[1] is the number inside the marker. That's because of the brackets (\d+) in your PAGE pattern: they capture the digits.
        elif line.strip() == "":
            save_current_paragraph(buffer)
        else:
            buffer.append(line)

    save_current_paragraph(buffer)
    return paragraphs

def split_sections(paragraphs):
    sections = []
    chapter = None

    for page, text in paragraphs:
        match = SECTION.match(text)
        if text.startswith("##") and text[3:] in CHAPTERS:
            # Chapter heading
            chapter = text[3:]
            section_no = None
            heading_path = chapter
            paragraphs = []
            sections.append({
                            "section_no": section_no,
                            "heading_path": heading_path,
                            "paragraphs": paragraphs
                            })
        elif match:
            # Section Heading
            section_no = match[1].rstrip(".")
            heading_path = f"{chapter} > {text[3:]}"
            paragraphs = []
            sections.append({
                        "section_no": section_no,
                        "heading_path": heading_path,
                        "paragraphs": paragraphs
                        })
        else:
            # Normal paragraph
            sections[-1]["paragraphs"].append((page, text))
    return sections

if __name__ == "__main__":
    path = Path(__file__).parent.parent / "knowledge" / "posh_handbook" / "v1.md"
    lines = path.read_text(encoding="utf-8").splitlines()
    print(len(lines))
    paragraphs = read_paragraphs(lines)
    print(len(paragraphs))

    # for i in range(30):
    #     print(paragraphs[i][1][:100] + "...")

    sections = split_sections(paragraphs)
    print(len(sections))
    for s in sections[:5]:
        print(s["section_no"], "|", s["heading_path"], "|", len(s["paragraphs"]))
