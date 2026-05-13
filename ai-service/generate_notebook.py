"""Generate the ai_tutor_colab.ipynb from the .py source."""
import json, re

# Read the source
with open("ai_tutor_colab.py", "r", encoding="utf-8") as f:
    source = f.read()

# Split into cell blocks by the box-drawing comment pattern
# Each "CELL N" comment marks a new cell
cell_blocks = re.split(r'\n# ┌─+┐\n# │\s+CELL \d+', source)

# Cell 1: Install dependencies (shell commands)
cell1_install = [
    "!pip install -q anthropic chromadb sentence-transformers\n",
    "!pip install -q fastapi uvicorn pyngrok python-multipart\n",
    "!pip install -q PyMuPDF python-docx python-pptx openpyxl\n",
    "!pip install -q Pillow pytesseract nest_asyncio\n",
    "!apt-get install -y -q tesseract-ocr\n",
    'print("✅ All packages installed!")'
]

# Cell 2+: extract code from each block (skip header comments)
def extract_code(block):
    lines = block.split("\n")
    # Skip the box-drawing border lines at the top
    code_lines = []
    started = False
    for line in lines:
        if line.startswith("# └") or line.startswith("# │"):
            continue
        if line.startswith("# ┌"):
            continue
        started = True
        if started:
            code_lines.append(line)
    # Strip leading/trailing blank lines
    text = "\n".join(code_lines).strip()
    return text

cells = []

# First cell: installs
cells.append({
    "cell_type": "code",
    "execution_count": None,
    "metadata": {},
    "outputs": [],
    "source": cell1_install
})

# Process remaining blocks (skip the first which is just the file header)
for i, block in enumerate(cell_blocks[1:], 1):
    code = extract_code(block)
    if not code.strip():
        continue
    # Convert to list of lines for ipynb format
    lines = code.split("\n")
    source_lines = [line + "\n" for line in lines[:-1]]
    if lines:
        source_lines.append(lines[-1])  # last line without trailing newline
    
    cells.append({
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": source_lines
    })

notebook = {
    "nbformat": 4,
    "nbformat_minor": 0,
    "metadata": {
        "colab": {"provenance": [], "name": "AI_Tutor_StudyBuddy.ipynb"},
        "kernelspec": {"name": "python3", "display_name": "Python 3"},
        "language_info": {"name": "python"}
    },
    "cells": cells
}

with open("AI_Tutor_StudyBuddy.ipynb", "w", encoding="utf-8") as f:
    json.dump(notebook, f, indent=1, ensure_ascii=False)

print(f"✅ Created AI_Tutor_StudyBuddy.ipynb with {len(cells)} cells")
