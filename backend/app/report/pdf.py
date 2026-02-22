# from typing import Dict, List
# from pathlib import Path

# from reportlab.lib.pagesizes import letter
# from reportlab.pdfgen import canvas


# def export_report_pdf(sections: Dict[str, List[str]], out_path: str) -> str:
#     Path(out_path).parent.mkdir(parents=True, exist_ok=True)
#     c = canvas.Canvas(out_path, pagesize=letter)
#     width, height = letter
#     y = height - 40

#     c.setFont("Helvetica-Bold", 16)
#     c.drawString(40, y, "Medical Report")
#     y -= 30

#     for title, lines in sections.items():
#         if y < 80:
#             c.showPage()
#             y = height - 40
#         c.setFont("Helvetica-Bold", 12)
#         c.drawString(40, y, title)
#         y -= 20
#         c.setFont("Helvetica", 10)
#         for line in lines:
#             if y < 60:
#                 c.showPage()
#                 y = height - 40
#                 c.setFont("Helvetica", 10)
#             text_obj = c.beginText(40, y)
#             text_obj.textLines(line)
#             c.drawText(text_obj)
#             y = text_obj.getY() - 10
#         y -= 10

#     c.save()
#     return out_path







from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from pathlib import Path

def export_report_pdf(sections: dict, out_path: str):
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(out_path, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("Structured Medical Report", styles['Title']))
    story.append(Spacer(1, 12))

    for title, lines in sections.items():
        story.append(Paragraph(title, styles['Heading2']))
        for line in lines:
            # Clean up tab characters for PDF readability
            clean_line = line.replace("\t", "    ")
            story.append(Paragraph(clean_line, styles['BodyText']))
        story.append(Spacer(1, 10))

    doc.build(story)