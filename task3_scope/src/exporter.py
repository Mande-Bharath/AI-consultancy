from pathlib import Path

from docx import Document
from reportlab.lib.pagesizes import letter  # type: ignore[import-untyped]
from reportlab.pdfgen import canvas  # type: ignore[import-untyped]

from .models import Scope


def export_markdown(scope: Scope, output_dir: str) -> str:
    path = Path(output_dir) / "proposal.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(scope.proposal, encoding="utf-8")
    return str(path)


def export_docx(scope: Scope, output_dir: str) -> str:
    path = Path(output_dir) / "proposal.docx"
    path.parent.mkdir(parents=True, exist_ok=True)
    document = Document()
    document.add_heading(f"Scope of Work — {scope.client}", 0)
    for line in scope.proposal.splitlines():
        if line.startswith("# "):
            continue
        if line.startswith("## "):
            document.add_heading(line.removeprefix("## ").strip(), level=1)
        elif line.startswith("- "):
            document.add_paragraph(line.removeprefix("- ").strip(), style="List Bullet")
        elif line:
            document.add_paragraph(line)
    document.save(str(path))
    return str(path)


def export_pdf(scope: Scope, output_dir: str) -> str:
    path = Path(output_dir) / "proposal.pdf"
    path.parent.mkdir(parents=True, exist_ok=True)
    pdf = canvas.Canvas(str(path), pagesize=letter)
    _width, height = letter
    y = height - 50
    for line in scope.proposal.splitlines():
        if y < 50:
            pdf.showPage()
            y = height - 50
        pdf.drawString(50, y, line[:100])
        y -= 18
    pdf.save()
    return str(path)
