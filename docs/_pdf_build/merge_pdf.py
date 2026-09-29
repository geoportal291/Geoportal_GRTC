# -*- coding: utf-8 -*-
"""Renderiza la portada (template 03) y la fusiona como pagina 1 del cuerpo."""
import json
import os
import sys

PDF_SKILL_DIR = r"C:\Users\PC\.zcode\cli\plugins\cache\zcode-plugins-official\pdf\0.1.7\skills\pdf"
sys.path.insert(0, os.path.join(PDF_SKILL_DIR, "scripts"))

from cover_render import render_cover, detect_fonts  # noqa: E402
from pypdf import PdfReader, PdfWriter, Transformation  # noqa: E402

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(BASE), "GUIA_USO_ENSAYOS_SUELOS.pdf")

with open(os.path.join(BASE, "cover_content.json"), encoding="utf-8") as f:
    content = json.load(f)

palette = {
    "primary": "#746948",
    "secondary": "#867a55",
    "text": "#1f1e1c",
    "muted": "#807d76",
    "bg": "#ffffff",
}

fonts = detect_fonts()
render_cover("03", content, os.path.join(BASE, "cover.pdf"), palette=palette, fonts=fonts)
print("cover OK")

A4_W, A4_H = 595.28, 841.89


def normalize_page_to_a4(page):
    box = page.mediabox
    w, h = float(box.width), float(box.height)
    if abs(w - A4_W) > 2 or abs(h - A4_H) > 2:
        sx, sy = A4_W / w, A4_H / h
        page.add_transformation(Transformation().scale(sx=sx, sy=sy))
        page.mediabox.lower_left = (0, 0)
        page.mediabox.upper_right = (A4_W, A4_H)
    return page


writer = PdfWriter()
writer.add_page(normalize_page_to_a4(PdfReader(os.path.join(BASE, "cover.pdf")).pages[0]))
for page in PdfReader(os.path.join(BASE, "body.pdf")).pages:
    writer.add_page(normalize_page_to_a4(page))
writer.add_metadata({
    "/Title": "Guia de Uso - Modulo de Mecanica de Suelos del Geoportal GRTC",
    "/Author": "GRTC",
    "/Creator": "GRTC",
    "/Subject": "Manual de capacitacion del modulo de ensayos de mecanica de suelos",
})
with open(OUT, "wb") as f:
    writer.write(f)
print("final OK:", OUT, "paginas:", len(writer.pages))
