from datetime import datetime
import io
import os
import uuid
import pandas as pd
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
import streamlit as st

st.set_page_config(page_title="Generador de Cotizaciones - Bruselas", layout="wide")

st.title("📄 Generador de Cotizaciones - BRUSELAS GROUP EIRL")
st.markdown("---")

# --- GESTIÓN DE CORRELATIVO ---
ARCHIVO_CONTADOR = "contador.txt"
CORRELATIVO_INICIAL = 5960


def obtener_correlativo_actual() -> int:
    if os.path.exists(ARCHIVO_CONTADOR):
        try:
            with open(ARCHIVO_CONTADOR, "r", encoding="utf-8") as f:
                return int(f.read().strip())
        except (ValueError, OSError):
            return CORRELATIVO_INICIAL
    return CORRELATIVO_INICIAL


def guardar_correlativo(valor: int) -> None:
    try:
        with open(ARCHIVO_CONTADOR, "w", encoding="utf-8") as f:
            f.write(str(valor))
    except OSError:
        pass


def incrementar_y_guardar_correlativo() -> int:
    nuevo = obtener_correlativo_actual() + 1
    guardar_correlativo(nuevo)
    st.session_state.nro_secuencial = nuevo
    return nuevo


if "nro_secuencial" not in st.session_state:
    st.session_state.nro_secuencial = obtener_correlativo_actual()

if "ruc_input" not in st.session_state:
    st.session_state.ruc_input = "20607260525"
if "cliente_input" not in st.session_state:
    st.session_state.cliente_input = "ALIADOS ESTRATEGICOS DEL NORTE E.I.R.L."
if "direccion_input" not in st.session_state:
    st.session_state.direccion_input = "CALLE TACNA Nº 769 - OTUZCO - LA LIBERTAD"

if "pdf_cache" not in st.session_state:
    st.session_state.pdf_cache = None
if "pdf_numero_generado" not in st.session_state:
    st.session_state.pdf_numero_generado = None


def _bloque_letras_0_999(n: int) -> str:
    unidades = ("", "UN", "DOS", "TRES", "CUATRO", "CINCO", "SEIS", "SIETE", "OCHO", "NUEVE")
    decenas = ("", "DIEZ", "VEINTE", "TREINTA", "CUARENTA", "CINCUENTA", "SESENTA", "SETENTA", "OCHENTA", "NOVENTA")
    especiales_10_19 = (
        "DIEZ", "ONCE", "DOCE", "TRECE", "CATORCE", "QUINCE",
        "DIECISEIS", "DIECISIETE", "DIECIOCHO", "DIECINUEVE",
    )
    especiales_21_29 = (
        "VEINTIUN", "VEINTIDOS", "VEINTITRES", "VEINTICUATRO", "VEINTICINCO",
        "VEINTISEIS", "VEINTISIETE", "VEINTIOCHO", "VEINTINUEVE",
    )
    centenas = (
        "", "CIENTO", "DOSCIENTOS", "TRESCIENTOS", "CUATROCIENTOS", "QUINIENTOS",
        "SEISCIENTOS", "SETECIENTOS", "OCHOCIENTOS", "NOVECIENTOS",
    )

    if n == 0:
        return ""
    if n == 100:
        return "CIEN"

    c = n // 100
    resto = n % 100
    partes = []

    if c > 0:
        partes.append(centenas[c])

    if 10 <= resto <= 19:
        partes.append(especiales_10_19[resto - 10])
    elif 21 <= resto <= 29:
        partes.append(especiales_21_29[resto - 21])
    else:
        d = resto // 10
        u = resto % 10
        if d > 0:
            partes.append(decenas[d])
        if u > 0:
            partes.append(unidades[u])

    return " ".join(partes)


def numero_a_letras(monto: float) -> str:
    try:
        total_centavos = int(round(float(monto) * 100))
    except (TypeError, ValueError):
        return "VALOR INVÁLIDO"

    parte_entera = total_centavos // 100
    parte_decimal = total_centavos % 100

    if parte_entera == 0:
        texto_enteras = "CERO"
    else:
        millones = parte_entera // 1_000_000
        miles = (parte_entera % 1_000_000) // 1000
        cientos = parte_entera % 1000

        bloques = []
        if millones > 0:
            bloques.append("UN MILLON" if millones == 1 else f"{_bloque_letras_0_999(millones)} MILLONES")
        if miles > 0:
            bloques.append("MIL" if miles == 1 else f"{_bloque_letras_0_999(miles)} MIL")
        if cientos > 0:
            bloques.append(_bloque_letras_0_999(cientos))

        texto_enteras = " ".join(bloques)

    return f"{texto_enteras} CON {parte_decimal:02d}/100 SOLES"


# --- SECCIÓN 1: DATOS GENERALES ---
st.subheader("1. Información del Cliente y Cotización")

st.markdown("##### 🔍 Asistente de Consulta RUC (SUNAT)")
col_s1, col_s2 = st.columns([2, 3])
with col_s1:
    st.markdown(
        """
        <a href="https://e-consultaruc.sunat.gob.pe/cl-ti-itmrconsruc/jcrS00Alias" target="_blank"
           style="display: inline-block; background-color: #003366; color: white; padding: 8px 16px; border-radius: 6px; text-decoration: none; font-size: 13px; font-weight: bold; text-align: center;">
           🌐 Abrir Portal Oficial SUNAT
        </a>
        """,
        unsafe_allow_html=True,
    )
with col_s2:
    st.info("💡 Consulta el RUC en SUNAT, copia los datos y pégalos abajo.")

st.markdown("---")

col1, col2, col3 = st.columns(3)
with col1:
    nro_cotizacion_actual = f"000-{st.session_state.nro_secuencial}"
    st.text_input("N° de Cotización (Correlativo Automático)", value=nro_cotizacion_actual, disabled=True)
    ruc = st.text_input("RUC del Cliente", key="ruc_input")
with col2:
    fecha = st.date_input("Fecha", datetime.today())
    direccion = st.text_input("Dirección (Fiscal / SUNAT)", key="direccion_input")
with col3:
    cliente = st.text_input("Cliente (Razón Social)", key="cliente_input")
    codigo_ref = st.text_input("Código Interno / Ref", "002022-0007-0045")

st.markdown("---")

# --- SECCIÓN 2: DETALLE DE PRODUCTOS ---
st.subheader("2. Detalle de Productos y Precios")

if "productos_lista" not in st.session_state:
    st.session_state.productos_lista = [
        {
            "Cantidad": 20,
            "Código": "COCH4",
            "Descripción": "REPRODUCTOR / EQUIPO TECNOLÓGICO ESPECIALIZADO",
            "Marca": "NACIONAL",
            "Plazo Entrega": "10",
            "P.U. (Inc. IGV)": 399.90,
        }
    ]

nuevos_productos = []
for idx, prod in enumerate(st.session_state.productos_lista):
    st.markdown(f"**📦 Ítem N° {idx + 1}**")
    col_v1, col_v2 = st.columns(2)
    with col_v1:
        canti = st.number_input(f"Cantidad {idx + 1}", min_value=1, step=1, value=int(prod["Cantidad"]), key=f"cant_{idx}")
        codi = st.text_input(f"Código {idx + 1}", value=str(prod["Código"]), key=f"cod_{idx}")
        marca_v = st.text_input(f"Marca {idx + 1}", value=str(prod["Marca"]), key=f"mar_{idx}")
    with col_v2:
        plazo_v = st.text_input(f"Plazo Entrega {idx + 1}", value=str(prod["Plazo Entrega"]), key=f"pla_{idx}")
        pu_v = st.number_input(
            f"P.U. (Inc. IGV) {idx + 1}",
            min_value=0.0,
            format="%.2f",
            value=float(prod["P.U. (Inc. IGV)"]),
            key=f"pu_{idx}",
        )
    desc_v = st.text_area(f"Descripción {idx + 1}", value=str(prod["Descripción"]), key=f"desc_{idx}")

    nuevos_productos.append(
        {
            "Cantidad": canti,
            "Código": codi,
            "Descripción": desc_v,
            "Marca": marca_v,
            "Plazo Entrega": plazo_v,
            "P.U. (Inc. IGV)": pu_v,
        }
    )
    st.markdown("---")

st.session_state.productos_lista = nuevos_productos
df_limpio = pd.DataFrame(st.session_state.productos_lista)

col_add, col_rem = st.columns(2)
with col_add:
    if st.button("➕ Agregar otro producto"):
        st.session_state.productos_lista.append(
            {
                "Cantidad": 1,
                "Código": "",
                "Descripción": "",
                "Marca": "NACIONAL",
                "Plazo Entrega": "10",
                "P.U. (Inc. IGV)": 0.0,
            }
        )
        st.rerun()
with col_rem:
    if len(st.session_state.productos_lista) > 1 and st.button("🗑️ Quitar último producto"):
        st.session_state.productos_lista.pop()
        st.rerun()

df_limpio["Importe Total"] = df_limpio["Cantidad"] * df_limpio["P.U. (Inc. IGV)"]
importe_total_general = float(df_limpio["Importe Total"].sum())
monto_en_letras = numero_a_letras(importe_total_general)

df_mostrar_resumen = df_limpio[
    ["Cantidad", "Código", "Descripción", "Marca", "Plazo Entrega", "P.U. (Inc. IGV)", "Importe Total"]
].copy()
df_mostrar_resumen["P.U. (Inc. IGV)"] = df_mostrar_resumen["P.U. (Inc. IGV)"].map(lambda x: f"S/ {x:,.2f}")
df_mostrar_resumen["Importe Total"] = df_mostrar_resumen["Importe Total"].map(lambda x: f"S/ {x:,.2f}")
st.dataframe(df_mostrar_resumen, use_container_width=True, hide_index=True)

st.info(f"**Importe Total General acumulado:** S/ {importe_total_general:,.2f}  \n**En Letras:** *{monto_en_letras}*")
st.markdown("---")

# --- SECCIÓN 3: CONDICIONES COMERCIALES ---
st.subheader("3. Condiciones Comerciales")
c1, c2 = st.columns(2)
with c1:
    tiempo_entrega = st.text_input("Tiempo de Entrega", "En días calendarios")
    forma_pago = st.text_input("Forma de Pago", "Crédito comercial")
    validez = st.text_input("Validez de Oferta", "5 días")
with c2:
    garantia = st.text_input("Garantía", "01 año")
    ejecutivo = st.text_input("Ejecutivo de Ventas", "Melissa Quispe")
    moneda = st.text_input("Moneda", "S/. Soles")


def _preparar_marca_agua() -> str | None:
    if not os.path.exists("logo.png"):
        return None
    try:
        img = PILImage.open("logo.png").convert("RGBA")
        r, g, b, a = img.split()
        a = a.point(lambda x: int(x * 0.08))
        img = PILImage.merge("RGBA", (r, g, b, a))
        ruta = f"temp_watermark_{uuid.uuid4().hex}.png"
        img.save(ruta)
        return ruta
    except Exception:
        return None


def _preparar_sello() -> str | None:
    if not os.path.exists("sello.png"):
        return None
    try:
        img = PILImage.open("sello.png").convert("RGBA")
        pixels = []
        for r, g, b, a in img.getdata():
            if r > 225 and g > 225 and b > 225:
                pixels.append((255, 255, 255, 0))
            else:
                pixels.append((r, g, b, a))
        img.putdata(pixels)
        bbox = img.getbbox()
        if bbox:
            img = img.crop(bbox)
        ruta = f"temp_sello_{uuid.uuid4().hex}.png"
        img.save(ruta)
        return ruta
    except Exception:
        return None


def generar_pdf(nro_cotiz_str: str) -> io.BytesIO:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=30,
        leftMargin=30,
        topMargin=85,
        bottomMargin=255,
    )
    elements = []

    styles = getSampleStyleSheet()
    estilo_normal = ParagraphStyle("NormalCustom", parent=styles["Normal"], fontSize=9, leading=11)
    estilo_blanco_centrado = ParagraphStyle(
        "BlancoCentrado",
        parent=styles["Normal"],
        fontSize=9,
        leading=13,
        fontName="Helvetica-Bold",
        textColor=colors.white,
        alignment=1,
    )
    estilo_th = ParagraphStyle(
        "TH", parent=styles["Normal"], fontSize=8, leading=10, fontName="Helvetica-Bold", textColor=colors.white, alignment=1
    )
    estilo_td_left = ParagraphStyle("TDL", parent=styles["Normal"], fontSize=8, leading=10, alignment=0)
    estilo_td_center = ParagraphStyle("TDC", parent=styles["Normal"], fontSize=8, leading=10, alignment=1)
    estilo_td_right = ParagraphStyle("TDR", parent=styles["Normal"], fontSize=8, leading=10, alignment=2)

    elements.append(
        Paragraph(
            "<b>BRUSELAS GROUP EIRL</b>",
            ParagraphStyle("EmpresaGigante", fontSize=30, leading=34, textColor=colors.HexColor("#003366"), fontName="Helvetica-Bold"),
        )
    )
    elements.append(Spacer(1, 4))
    elements.append(Paragraph("CAL. FRANCISCO VIDAL DE LAOS NRO. 686 URB. LA VIÑA LIMA - LIMA - SAN LUIS", estilo_normal))
    elements.append(Paragraph("RUC: 20611576456 | ventasschag@gmail.com | (051) 6514075 / +51 917 386 419", estilo_normal))
    elements.append(Spacer(1, 10))

    info_data = [
        [Paragraph(f"<b>CODIGO:</b> {codigo_ref}", estilo_normal), Paragraph(f"<b>FECHA:</b> {fecha.strftime('%d/%m/%Y')}", estilo_blanco_centrado)],
        [Paragraph(f"<b>CLIENTE:</b> {cliente}", estilo_normal), Paragraph(f"<b>PROF. N°:</b> {nro_cotiz_str}", estilo_blanco_centrado)],
        [Paragraph(f"<b>DIRECCION:</b> {direccion}", estilo_normal), ""],
        [Paragraph(f"<b>RUC:</b> {ruc}", estilo_normal), ""],
    ]
    t_info = Table(info_data, colWidths=[382, 170])
    t_info.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("BACKGROUND", (1, 0), (1, 1), colors.HexColor("#003366")),
                ("SPAN", (1, 2), (1, 3)),
                ("TOPPADDING", (1, 0), (1, 1), 5),
                ("BOTTOMPADDING", (1, 0), (1, 1), 5),
                ("LEFTPADDING", (1, 0), (1, 1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    elements.append(t_info)
    elements.append(Spacer(1, 15))

    prod_data = [
        [
            Paragraph("CANT.", estilo_th),
            Paragraph("CODIGO", estilo_th),
            Paragraph("DESCRIPCION", estilo_th),
            Paragraph("MARCA", estilo_th),
            Paragraph("PLAZO", estilo_th),
            Paragraph("P.U.", estilo_th),
            Paragraph("IMPORTE", estilo_th),
        ]
    ]
    col_widths = [40, 60, 192, 55, 55, 65, 85]

    for _, row in df_limpio.iterrows():
        cant_val = int(row["Cantidad"])
        pu_val = float(row["P.U. (Inc. IGV)"])
        imp_val = float(row["Importe Total"])
        prod_data.append(
            [
                Paragraph(str(cant_val), estilo_td_center),
                Paragraph(str(row["Código"]) if pd.notna(row["Código"]) else "", estilo_td_center),
                Paragraph(str(row["Descripción"]) if pd.notna(row["Descripción"]) else "", estilo_td_left),
                Paragraph(str(row["Marca"]) if pd.notna(row["Marca"]) else "", estilo_td_center),
                Paragraph(str(row["Plazo Entrega"]) if pd.notna(row["Plazo Entrega"]) else "", estilo_td_center),
                Paragraph(f"S/ {pu_val:,.2f}", estilo_td_right),
                Paragraph(f"S/ {imp_val:,.2f}", estilo_td_right),
            ]
        )

    t_prod = Table(prod_data, colWidths=col_widths, repeatRows=1)
    t_prod.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#003366")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(t_prod)

    watermark_path = _preparar_marca_agua()
    sello_path_proc = _preparar_sello()

    subtotal = importe_total_general / 1.18
    igv = importe_total_general - subtotal

    def on_page(canvas, doc_obj):
        canvas.saveState()

        # Fondo y franjas superiores/inferiores
        canvas.setFillColor(colors.HexColor("#F2F6F9"))
        canvas.rect(0, 0, 612, 792, fill=1, stroke=0)

        canvas.setFillColor(colors.HexColor("#003366"))
        canvas.rect(0, 721, 612, 71, fill=1, stroke=0)
        canvas.setFillColor(colors.white)
        canvas.setFont("Helvetica-Bold", 10)
        canvas.drawString(30, 765, "BRUSELAS GROUP EIRL")
        canvas.setFont("Helvetica", 8)
        canvas.drawString(30, 745, "PROPUESTA ECONÓMICA Y COMERCIAL")
        canvas.drawRightString(
            582, 755, "■ f: /BruselasGroup   |   ■ WA: +51 917 386 419   |   ■ IG: @BruselasGroup   |   ■ TK: @BruselasEIRL"
        )

        canvas.setFillColor(colors.HexColor("#003366"))
        canvas.rect(0, 0, 612, 35, fill=1, stroke=0)
        canvas.setFillColor(colors.white)
        canvas.setFont("Helvetica-Bold", 8)
        canvas.drawCentredString(
            306, 13, "CAL. FRANCISCO VIDAL DE LAOS NRO. 686 URB. LA VIÑA LIMA - LIMA - SAN LUIS - 917386419 - www.ventasschag.com"
        )

        # Marca de agua centrada y suave
        if watermark_path and os.path.exists(watermark_path):
            try:
                canvas.drawImage(watermark_path, 136, 330, width=340, height=240, mask="auto", preserveAspectRatio=True)
            except Exception:
                pass

        # --- BLOQUE 1: CONDICIONES (IZQ) + TOTALES (DER) ---
        estilo_c_label = ParagraphStyle("CL", fontName="Helvetica-BoldOblique", fontSize=7, leading=10)
        estilo_c_val = ParagraphStyle("CV", fontName="Helvetica-Oblique", fontSize=7, leading=10)
        estilo_tot_lbl = ParagraphStyle("TL", fontName="Helvetica-Bold", fontSize=8.5, leading=11, textColor=colors.white)
        estilo_tot_val = ParagraphStyle("TV", fontName="Helvetica-Bold", fontSize=8.5, leading=11, alignment=2)
        estilo_letras = ParagraphStyle("LC", fontName="Helvetica-Oblique", fontSize=8.5, leading=11)

        cond_rows = [
            [Paragraph("TIEMPO ENTREGA", estilo_c_label), Paragraph(f": {tiempo_entrega}", estilo_c_val)],
            [Paragraph("RAZÓN SOCIAL", estilo_c_label), Paragraph(": Bruselas Group EIRL", estilo_c_val)],
            [Paragraph("FORMA DE PAGO", estilo_c_label), Paragraph(f": {forma_pago}", estilo_c_val)],
            [Paragraph("MONEDA", estilo_c_label), Paragraph(f": {moneda}", estilo_c_val)],
            [Paragraph("VALIDEZ DE OFERTA", estilo_c_label), Paragraph(f": {validez}", estilo_c_val)],
            [Paragraph("GARANTÍA", estilo_c_label), Paragraph(f": {garantia}", estilo_c_val)],
            [Paragraph("EJECUTIVO DE VENTAS", estilo_c_label), Paragraph(f": {ejecutivo}", estilo_c_val)],
        ]
        t_cond_pdf = Table(cond_rows, colWidths=[115, 195])
        t_cond_pdf.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))

        tot_rows = [
            [Paragraph("IMPORTE", estilo_tot_lbl), Paragraph(f"S/ {subtotal:,.2f}", estilo_tot_val)],
            [Paragraph("IGV", estilo_tot_lbl), Paragraph(f"S/ {igv:,.2f}", estilo_tot_val)],
            [Paragraph("TOTAL", estilo_tot_lbl), Paragraph(f"S/ {importe_total_general:,.2f}", estilo_tot_val)],
        ]
        t_tot_pdf = Table(tot_rows, colWidths=[85, 137])
        t_tot_pdf.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#003366")),
                    ("BACKGROUND", (1, 0), (1, -1), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#003366")),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ]
            )
        )

        # Fila superior: Condiciones + Totales en y=155
        master_top = Table([[t_cond_pdf, t_tot_pdf]], colWidths=[330, 222])
        master_top.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
        master_top.wrapOn(canvas, 552, 100)
        master_top.drawOn(canvas, 30, 152)

        # --- BLOQUE 2: SELLO Y FIRMA (DERECHA, SIN TOCAR TOTALES NI SON) ---
        if sello_path_proc and os.path.exists(sello_path_proc):
            try:
                canvas.drawImage(sello_path_proc, 385, 104, width=165, height=44, mask="auto", preserveAspectRatio=True)
            except Exception:
                pass

        canvas.setStrokeColor(colors.HexColor("#003366"))
        canvas.setLineWidth(0.6)
        canvas.line(360, 101, 582, 101)
        canvas.setFillColor(colors.HexColor("#003366"))
        canvas.setFont("Helvetica-Bold", 7.5)
        canvas.drawCentredString(471, 91, "BRUSELAS GROUP EIRL - RUC: 20611576456")

        # --- BLOQUE 3: CUADRO SON (POR ENCIMA DEL PIE AZUL DE 35PT) ---
        t_let = Table([[Paragraph(f"<b>SON:</b> &nbsp; {monto_en_letras}", estilo_letras)]], colWidths=[552])
        t_let.setStyle(
            TableStyle(
                [
                    ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#666666")),
                    ("BACKGROUND", (0, 0), (-1, -1), colors.white),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        t_let.wrapOn(canvas, 552, 28)
        t_let.drawOn(canvas, 30, 48)

        canvas.restoreState()

    try:
        doc.build(elements, onFirstPage=on_page, onLaterPages=on_page)
    finally:
        for ruta in (watermark_path, sello_path_proc):
            if ruta and os.path.exists(ruta):
                try:
                    os.remove(ruta)
                except OSError:
                    pass

    buffer.seek(0)
    return buffer


st.markdown("---")
col_b1, col_b2, col_b3 = st.columns(3)

with col_b1:
    if st.button("🧾 Generar PDF con este Correlativo", type="primary"):
        st.session_state.pdf_cache = generar_pdf(nro_cotizacion_actual).getvalue()
        st.session_state.pdf_numero_generado = st.session_state.nro_secuencial

with col_b2:
    if st.session_state.pdf_cache is not None:
        num_pdf = st.session_state.pdf_numero_generado
        st.download_button(
            label=f"📥 Descargar Cotización 000-{num_pdf}.pdf",
            data=st.session_state.pdf_cache,
            file_name=f"Cotizacion_{num_pdf}.pdf",
            mime="application/pdf",
        )

with col_b3:
    if st.button("🔄 Avanzar Siguiente N° de Cotización"):
        incrementar_y_guardar_correlativo()
        st.session_state.pdf_cache = None
        st.session_state.pdf_numero_generado = None
        st.rerun()
