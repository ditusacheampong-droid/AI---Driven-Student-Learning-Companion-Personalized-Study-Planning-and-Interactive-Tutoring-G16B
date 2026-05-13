import pptx
from pptx import Presentation
import sys

def extract_all_text(pptx_path):
    prs = Presentation(pptx_path)
    full_text = []
    for i, slide in enumerate(prs.slides, 1):
        slide_text = []
        for shape in slide.shapes:
            # 1. Direct text
            if hasattr(shape, "text") and shape.text.strip():
                slide_text.append(shape.text.strip())
            # 2. Tables
            if shape.has_table:
                for row in shape.table.rows:
                    for cell in row.cells:
                        if cell.text.strip():
                            slide_text.append(cell.text.strip())
            # 3. Groups (recursive ideally, but let's check one level)
            if shape.shape_type == 6: # Group
                 for subshape in shape.shapes:
                     if hasattr(subshape, "text") and subshape.text.strip():
                         slide_text.append(subshape.text.strip())
        
        # 4. Notes
        if slide.has_notes_slide:
            notes = slide.notes_slide.notes_text_frame.text
            if notes.strip():
                slide_text.append(f"(Note: {notes.strip()})")
                
        if slide_text:
            full_text.append(f"--- Slide {i} ---\n" + "\n".join(slide_text))
            
    return "\n\n".join(full_text)

if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(extract_all_text(sys.argv[1]))
