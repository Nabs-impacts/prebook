import asyncio
import io
import re
import secrets
from dataclasses import dataclass

import pikepdf
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas

WATERMARK_PREFIX = "PBWM"
WATERMARK_PATTERN = re.compile(r"PBWM:([0-9a-fA-F]{32})")
METADATA_PATTERN = re.compile(r"([0-9a-fA-F]{32})")
FOOTER_FONT_SIZE = 7.5
DIAGONAL_ALPHA = 0.07


@dataclass(frozen=True, slots=True)
class WatermarkContext:
    watermark_id: str
    buyer_name: str
    buyer_email: str
    order_reference: str
    ebook_title: str


class WatermarkService:
    def __init__(self, max_source_bytes: int) -> None:
        self._max_source_bytes = max_source_bytes

    async def create_watermarked_pdf(self, source: bytes, context: WatermarkContext) -> bytes:
        return await asyncio.to_thread(self._create_sync, source, context)

    async def trace_watermark_id(self, content: bytes) -> str | None:
        return await asyncio.to_thread(self._trace_sync, content)

    def _create_sync(self, source: bytes, context: WatermarkContext) -> bytes:
        if not source.startswith(b"%PDF-"):
            raise ValueError("Le fichier fourni n'est pas un PDF valide.")
        if len(source) > self._max_source_bytes:
            raise ValueError("Le PDF source dépasse la taille maximale autorisée.")

        reader = PdfReader(io.BytesIO(source))
        writer = PdfWriter(clone_from=reader)
        for page in writer.pages:
            width = float(page.mediabox.width)
            height = float(page.mediabox.height)
            overlay = self._build_overlay(width, height, context)
            page.merge_page(PdfReader(io.BytesIO(overlay)).pages[0])

        intermediate = io.BytesIO()
        writer.write(intermediate)
        intermediate.seek(0)
        return self._protect(intermediate.getvalue(), context)

    def _build_overlay(self, width: float, height: float, context: WatermarkContext) -> bytes:
        buffer = io.BytesIO()
        pdf_canvas = canvas.Canvas(buffer, pagesize=(width, height))

        pdf_canvas.saveState()
        pdf_canvas.setFillAlpha(DIAGONAL_ALPHA)
        pdf_canvas.setFillGray(0.4)
        pdf_canvas.translate(width / 2, height / 2)
        pdf_canvas.rotate(45)
        diagonal_size = max(18.0, min(width, height) / 9)
        pdf_canvas.setFont("Helvetica-Bold", diagonal_size)
        pdf_canvas.drawCentredString(0, 0, "LICENCE PERSONNELLE")
        pdf_canvas.restoreState()

        footer = self._footer_text(context)
        pdf_canvas.setFillAlpha(1)
        pdf_canvas.setFillGray(0.35)
        pdf_canvas.setFont("Helvetica", FOOTER_FONT_SIZE)
        footer_width = pdf_canvas.stringWidth(footer, "Helvetica", FOOTER_FONT_SIZE)
        if footer_width > width - 24 and footer_width > 0:
            scale = max(0.5, (width - 24) / footer_width)
            pdf_canvas.setFont("Helvetica", FOOTER_FONT_SIZE * scale)
        pdf_canvas.drawString(12, 10, footer)

        token = f"{WATERMARK_PREFIX}:{context.watermark_id}"
        pdf_canvas.setFont("Helvetica", 8)
        for row in range(1, 6):
            y = height * row / 6
            for column in range(3):
                x = width * (column + 0.5) / 3
                text_object = pdf_canvas.beginText(x, y)
                text_object.setTextRenderMode(3)
                text_object.setFont("Helvetica", 8)
                text_object.textLine(token)
                pdf_canvas.drawText(text_object)

        pdf_canvas.save()
        return buffer.getvalue()

    def _footer_text(self, context: WatermarkContext) -> str:
        name = " ".join(context.buyer_name.split())[:80]
        email = " ".join(context.buyer_email.split())[:120]
        reference = " ".join(context.order_reference.split())[:16]
        return f"Licence personnelle : {name} - {email} - commande {reference}"

    def _protect(self, content: bytes, context: WatermarkContext) -> bytes:
        owner_password = secrets.token_urlsafe(32)
        output = io.BytesIO()
        with pikepdf.open(io.BytesIO(content)) as pdf:
            pdf.docinfo["/Title"] = " ".join(context.ebook_title.split())[:255]
            pdf.docinfo["/Author"] = "Prebook"
            pdf.docinfo["/Creator"] = "Prebook DRM social"
            pdf.docinfo["/Producer"] = "Prebook"
            pdf.docinfo["/Keywords"] = context.watermark_id
            pdf.docinfo["/Subject"] = f"Prebook watermark {context.watermark_id}"
            with pdf.open_metadata(set_pikepdf_as_editor=False) as metadata:
                metadata["dc:title"] = " ".join(context.ebook_title.split())[:255]
                metadata["dc:creator"] = ["Prebook"]
                metadata["dc:description"] = f"Prebook watermark {context.watermark_id}"
                metadata["pdf:Keywords"] = context.watermark_id
            permissions = pikepdf.Permissions(
                accessibility=True,
                extract=False,
                modify_annotation=False,
                modify_assembly=False,
                modify_form=False,
                modify_other=False,
                print_lowres=True,
                print_highres=True,
            )
            pdf.save(
                output,
                encryption=pikepdf.Encryption(
                    owner=owner_password,
                    user="",
                    R=6,
                    allow=permissions,
                ),
            )
        return output.getvalue()

    def _trace_sync(self, content: bytes) -> str | None:
        if not content.startswith(b"%PDF-"):
            return None
        metadata_id = self._extract_metadata_id(content)
        if metadata_id is not None:
            return metadata_id
        try:
            reader = PdfReader(io.BytesIO(content))
            for page in reader.pages:
                match = WATERMARK_PATTERN.search(page.extract_text() or "")
                if match is not None:
                    return match.group(1).lower()
        except Exception:
            return None
        return None

    def _extract_metadata_id(self, content: bytes) -> str | None:
        try:
            with pikepdf.open(io.BytesIO(content)) as pdf:
                for key in ("/Keywords", "/Subject", "/Title"):
                    value = pdf.docinfo.get(key)
                    if value is None:
                        continue
                    match = METADATA_PATTERN.search(str(value))
                    if match is not None:
                        return match.group(1).lower()
                try:
                    with pdf.open_metadata() as metadata:
                        for key in ("pdf:Keywords", "dc:description", "dc:title"):
                            value = metadata.get(key)
                            if value is None:
                                continue
                            match = METADATA_PATTERN.search(str(value))
                            if match is not None:
                                return match.group(1).lower()
                except Exception:
                    return None
        except Exception:
            return None
        return None
