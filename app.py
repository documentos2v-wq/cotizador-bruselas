from datetime import datetime
import io
import os
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
import streamlit as st
from PIL import Image as PILImage

# --- PALETA "BAJO EL MAR" ---
COLOR_PRINCIPAL = colors.HexColor("#0097A7")   # Turquesa oscuro / teal
COLOR_SECUNDARIO = colors.HexColor("#18C4DC")  # Cian brillante / turquesa claro
COLOR_OSCURO_TEXTO = colors.HexColor("#005A66")
COLOR_FONDO_SUAVE = colors.HexColor("#EEF8FA")
HEX_BOTON_SUNAT = "#0097A7"

st.set_page_config(page_title="Cotizaciones - Bruselas", layout="wide")

# --- CSS COMPACTO PC + CELULAR ---
st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1.1rem;
            padding-bottom: 2.2rem;
            max-width: 1180px;
        }
        h1 { font-size: 1.45rem !important; margin-bottom: 0.25rem !important; }
        h3, .stSubheader { font-size: 1.08rem !important; margin-top: 0.6rem !important; margin-bottom: 0.35rem !important; }
        hr { margin: 0.55rem 0 !important; }

        /* Inputs y botones más compactos */
        div[data-testid="stTextInput"] input,
        div[data-testid="stNumberInput"] input,
        div[data-testid="stDateInput"] input {
            min-height: 2.1rem !important;
            height: 2.1rem !important;
            padding-top: 0.2rem !important;
            padding-bottom: 0.2rem !important;
            font-size: 0.86rem !important;
            border-radius: 6px !important;
        }
        div[data-testid="stTextArea"] textarea {
            min-height: 64px !important;
            padding: 0.35rem 0.55rem !important;
            font-size: 0.86rem !important;
            border-radius: 6px !important;
        }
        label[data-testid="stWidgetLabel"] p {
            font-size: 0.78rem !important;
            margin-bottom: 0.15rem !important;
            font-weight: 600 !important;
        }
        div[data-testid="stVerticalBlock"] > div {
            gap: 0.35rem;
        }
        .stButton > button,
        .stDownloadButton > button {
            min-height: 2.2rem !important;
            height: 2.2rem !important;
            padding: 0.25rem 0.75rem !important;
            font-size: 0.84rem !important;
            border-radius: 6px !important;
            width: 100%;
        }
        .stDownloadButton > button[kind="primary"] {
            background-color: #0097A7 !important;
            border-color: #0097A7 !important;
        }
        .stDownloadButton > button[kind="primary"]:hover {
            background-color: #007A87 !important;
            border-color: #007A87 !important;
        }
        .sunat-bar {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: 0.6rem;
            background: #EEF8FA;
            border: 1px solid #B2EBF2;
            border-radius: 8px;
            padding: 0.45rem 0.75rem;
            margin-bottom: 0.5rem;
            font-size: 0.82rem;
        }
        .sunat-btn {
            background-color: #0097A7;
            color: #fff !important;
            padding: 0.32rem 0.75rem;
            border-radius: 6px;
            text-decoration: none;
            font-weight: 700;
            white-space: nowrap;
        }
        .item-card {
            background: #FAFDFD;
            border: 1px solid #D6EEF2;
            border-left: 3px solid #0097A7;
            border-radius: 7px;
            padding: 0.55rem 0.7rem;
            margin-bottom: 0.45rem;
        }
        .resumen-pill {
            background: #EEF8FA;
            border: 1px solid #B2EBF2;
            border-radius: 7px;
            padding: 0.45rem 0.75rem;
            font-size: 0.86rem;
        }
        @media (max-width: 640px) {
            .block-container { padding-left: 0.7rem; padding-right: 0.7rem; }
            h1 { font-size: 1.2rem !important; }
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("📄 Cotizaciones · BRUSELAS GROUP EIRL")

# --- GESTIÓN DE CORRELATIVO PERSISTENTE ---
ARCHIVO_CONTADOR = "contador.txt"
CORRELATIVO_INICIAL = 650

def formatear_nro_cotizacion(nro: int) -> str:
    return f"0001-{int(nro):05d}"

def obtener_correlativo_actual():
    if os.path.exists(ARCHIVO_CONTADOR):
        try:
            with open(ARCHIVO_CONTADOR, "r") as f:
                val = int(f.read().strip())
        except:
            val = CORRELATIVO_INICIAL
    else:
        val = CORRELATIVO_INICIAL
    return val

def guardar_correlativo(nuevo: int):
    try:
        with open(ARCHIVO_CONTADOR, "w") as f:
            f.write(str(int(nuevo)))
    except:
        pass

def incrementar_y_guardar_correlativo():
    actual = obtener_correlativo_actual()
    nuevo = actual + 1
    guardar_correlativo(nuevo)
    return nuevo

if 'nro_secuencial' not in st.session_state:
    st.session_state.nro_secuencial = obtener_correlativo_actual()

if 'ruc_input' not in st.session_state:
    st.session_state.ruc_input = ""
if 'cliente_input' not in st.session_state:
    st.session_state.cliente_input = ""
if 'direccion_input' not in st.session_state:
    st.session_state.direccion_input = ""

# --- FUNCIÓN PARA CONVERTIR NÚMEROS A LETRAS ---
def numero_a_letras(monto):
    unidades = ("", "UN", "DOS", "TRES", "CUATRO", "CINCO", "SEIS", "SIETE", "OCHO", "NUEVE")
    decenas = ("", "DIEZ", "VEINTE", "TREINTA", "CUARENTA", "CINCUENTA", "SESENTA", "SETENTA", "OCHENTA", "NOVENTA")
    diez_a_veinte = ("DIEZ", "ONCE", "DOCE", "TRECE", "CATORCE", "QUINCE", "DIECISEIS", "DIECISIETE", "DIECIOCHO", "DIECINUEVE")
    centenas = ("", "CIENTO", "DOSCIENTOS", "TRESCIENTOS", "CUATROCIENTOS", "QUINIENTOS", "SEISCIENTOS", "SETECIENTOS", "OCHOCIENTOS", "NOVECIENTOS")

    try:
        parte_enteras = int(monto)
        parte_decimal = int(round((monto - parte_enteras) * 100))
    except:
        return "VALOR INVÁLIDO"

    if parte_enteras == 0:
        texto_enteras = "CERO"
    elif parte_enteras == 1000:
        texto_enteras = "UN MIL"
    else:
        miles = parte_enteras // 1000
        cientos = parte_enteras % 1000
        texto_miles = ""
        if miles > 0:
            if miles == 1:
                texto_miles = "UN MIL"
            else:
                c, d, u = miles // 100, (miles % 100) // 10, miles % 10
                t_m = ""
                if c > 0: t_m += centenas[c] + " "
                if d == 1: t_m += diez_a_veinte[u] + " "
                elif d > 1:
                    t_m += decenas[d]
                    if u > 0: t_m += " Y " + unidades[u] + " "
                elif u > 0: t_m += unidades[u] + " "
                texto_miles = t_m.strip() + " MIL "
        texto_cientos = ""
        if cientos > 0:
            if cientos == 100:
                texto_cientos = "CIEN"
            else:
                c, d, u = cientos // 100, (cientos % 100) // 10, cientos % 10
                if c > 0: texto_cientos += centenas[c] + " "
                if d == 1: texto_cientos += diez_a_veinte[u] + " "
                elif d > 1:
                    texto_cientos += decenas[d]
                    if u > 0: t_m_u = " Y " + unidades[u] + " "; texto_cientos += t_m_u
                elif u > 0: texto_cientos += unidades[u] + " "
        texto_enteras = (texto_miles + texto_cientos).strip()

    return f"{texto_enteras} CON {parte_decimal:02d}/100 SOLES"

# --- SECCIÓN 1: CLIENTE Y CORRELATIVO ---
st.subheader("1. Cliente y Cotización")

st.markdown(
    """
    <div class="sunat-bar">
        <a class="sunat-btn" href="https://e-consultaruc.sunat.gob.pe/cl-ti-itmrconsruc/jcrS00Alias" target="_blank">🌐 SUNAT RUC</a>
        <span>Consulta en SUNAT y pega RUC, razón social y dirección.</span>
    </div>
    """,
    unsafe_allow_html=True,
)

nro_cotizacion_actual = formatear_nro_cotizacion(st.session_state.nro_secuencial)

c1, c2, c3, c4 = st.columns([1.2, 1.1, 0.7, 1.0])
with c1:
    st.text_input("N° Cotización", value=nro_cotizacion_actual, disabled=True)
with c2:
    nuevo_nro_manual = st.number_input(
        "Correlativo",
        min_value=1,
        max_value=99999,
        step=1,
        value=int(st.session_state.nro_secuencial),
        key="correlativo_manual_input",
    )
with c3:
    st.markdown("<div style='height: 1.35rem;'></div>", unsafe_allow_html=True)
    if st.button("Aplicar"):
        st.session_state.nro_secuencial = int(nuevo_nro_manual)
        guardar_correlativo(int(nuevo_nro_manual))
        st.rerun()
with c4:
    fecha = st.date_input("Fecha", datetime.today())

d1, d2, d3, d4 = st.columns([1.0, 1.6, 1.6, 1.0])
with d1:
    ruc = st.text_input("RUC", key="ruc_input", placeholder="20XXXXXXXXX")
with d2:
    cliente = st.text_input("Razón Social", key="cliente_input", placeholder="Nombre del cliente")
with d3:
    direccion = st.text_input("Dirección Fiscal", key="direccion_input", placeholder="Dirección SUNAT")
with d4:
    codigo_ref = st.text_input("Ref. Interna", "002022-0007-0045")

# --- SECCIÓN 2: PRODUCTOS ---
st.subheader("2. Productos")

if 'productos_lista' not in st.session_state:
    st.session_state.productos_lista = [
        {
            "Cantidad": None,
            "Código": "BRUC002",
            "Descripción": "",
            "Marca": "",
            "Plazo Entrega": "10",
            "P.U. (Inc. IGV)": None,
        }
    ]

nuevos_productos = []
for idx, prod in enumerate(st.session_state.productos_lista):
    st.markdown(f"<div class='item-card'><b>Ítem {idx + 1}</b></div>", unsafe_allow_html=True)
    p1, p2, p3, p4, p5 = st.columns([0.8, 1.1, 1.1, 0.8, 1.1])
    with p1:
        canti = st.number_input("Cant.", min_value=0, step=1, value=prod["Cantidad"], placeholder="0", key=f"cant_{idx}")
    with p2:
        codi = st.text_input("Código", value=str(prod["Código"]), key=f"cod_{idx}")
    with p3:
        marca_v = st.text_input("Marca", value=str(prod["Marca"]), placeholder="Marca", key=f"mar_{idx}")
    with p4:
        plazo_v = st.text_input("Plazo", value=str(prod["Plazo Entrega"]), key=f"pla_{idx}")
    with p5:
        pu_v = st.number_input("P.U. c/IGV", min_value=0.0, format="%.2f", value=prod["P.U. (Inc. IGV)"], placeholder="0.00", key=f"pu_{idx}")

    desc_v = st.text_area("Descripción", value=str(prod["Descripción"]), placeholder="Detalle del producto", key=f"desc_{idx}")

    nuevos_productos.append({
        "Cantidad": canti,
        "Código": codi,
        "Descripción": desc_v,
        "Marca": marca_v,
        "Plazo Entrega": plazo_v,
        "P.U. (Inc. IGV)": pu_v,
    })

st.session_state.productos_lista = nuevos_productos
df_limpio = pd.DataFrame(st.session_state.productos_lista)

b_add, b_rem, b_clr = st.columns([1, 1, 1])
with b_add:
    if st.button("➕ Ítem"):
        st.session_state.productos_lista.append({
            "Cantidad": None, "Código": "BRUC002", "Descripción": "",
            "Marca": "", "Plazo Entrega": "10", "P.U. (Inc. IGV)": None,
        })
        st.rerun()
with b_rem:
    if len(st.session_state.productos_lista) > 1 and st.button("🗑️ Quitar"):
        st.session_state.productos_lista.pop()
        st.rerun()
with b_clr:
    if st.button("🧹 Limpiar cliente"):
        st.session_state.ruc_input = ""
        st.session_state.cliente_input = ""
        st.session_state.direccion_input = ""
        st.rerun()

cant_num = df_limpio['Cantidad'].fillna(0).astype(int)
pu_num = df_limpio['P.U. (Inc. IGV)'].fillna(0.0).astype(float)
df_limpio['Importe Total'] = cant_num * pu_num
importe_total_general = float(df_limpio['Importe Total'].sum())
monto_en_letras = numero_a_letras(importe_total_general)

df_resumen = df_limpio[['Cantidad', 'Código', 'Descripción', 'Marca', 'Plazo Entrega', 'P.U. (Inc. IGV)', 'Importe Total']].copy()
df_resumen['Cantidad'] = df_resumen['Cantidad'].fillna(0).astype(int)
df_resumen['P.U. (Inc. IGV)'] = df_resumen['P.U. (Inc. IGV)'].fillna(0.0).apply(lambda x: f"S/ {x:,.2f}")
df_resumen['Importe Total'] = df_resumen['Importe Total'].apply(lambda x: f"S/ {x:,.2f}")
st.dataframe(df_resumen, use_container_width=True, hide_index=True, height=135)

st.markdown(
    f"<div class='resumen-pill'><b>Total:</b> S/ {importe_total_general:,.2f} &nbsp;|&nbsp; <b>SON:</b> {monto_en_letras}</div>",
    unsafe_allow_html=True,
)

# --- SECCIÓN 3: CONDICIONES ---
with st.expander("3. Condiciones comerciales", expanded=False):
    cc1, cc2, cc3 = st.columns(3)
    with cc1:
        tiempo_entrega = st.text_input("Entrega", "En días calendarios")
        garantia = st.text_input("Garantía", "01 año")
    with cc2:
        forma_pago = st.text_input("Pago", "Crédito comercial")
        ejecutivo = st.text_input("Ejecutivo", "Melissa Quispe")
    with cc3:
        validez = st.text_input("Validez", "5 días")
        moneda = st.text_input("Moneda", "S/. Soles")

# --- FUNCIÓN PARA GENERAR EL PDF ---
def generar_pdf(nro_cotiz_str):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=30, leftMargin=30, topMargin=85, bottomMargin=40)
    elements = []

    styles = getSampleStyleSheet()
    estilo_normal = ParagraphStyle('NormalCustom', parent=styles['Normal'], fontSize=9, leading=11)
    estilo_blanco_centrado = ParagraphStyle(
        'BlancoCentrado', parent=styles['Normal'], fontSize=9, leading=14,
        fontName="Helvetica-Bold", textColor=colors.white, alignment=1,
    )
    estilo_th = ParagraphStyle('TH', parent=styles['Normal'], fontSize=8, leading=10, fontName="Helvetica-Bold", textColor=colors.white, alignment=1)
    estilo_td_left = ParagraphStyle('TDL', parent=styles['Normal'], fontSize=8, leading=10, alignment=0)
    estilo_td_center = ParagraphStyle('TDC', parent=styles['Normal'], fontSize=8, leading=10, alignment=1)
    estilo_td_right = ParagraphStyle('TDR', parent=styles['Normal'], fontSize=8, leading=10, alignment=2)

    elements.append(Paragraph("<b>BRUSELAS GROUP EIRL</b>", ParagraphStyle('EmpresaGigante', fontSize=32, leading=36, textColor=COLOR_PRINCIPAL, fontName="Helvetica-Bold")))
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
    t_info.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BACKGROUND', (1, 0), (1, 0), COLOR_SECUNDARIO),
        ('BACKGROUND', (1, 1), (1, 1), COLOR_PRINCIPAL),
        ('TOPPADDING', (1, 0), (1, 1), 5),
        ('BOTTOMPADDING', (1, 0), (1, 1), 5),
        ('LEFTPADDING', (1, 0), (1, 1), 8),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ('ROUNDEDCORNERS', [8, 8, 8, 8]),
    ]))
    elements.append(t_info)
    elements.append(Spacer(1, 15))

    prod_data = [[
        Paragraph("CANT.", estilo_th), Paragraph("CODIGO", estilo_th), Paragraph("DESCRIPCION", estilo_th),
        Paragraph("MARCA", estilo_th), Paragraph("PLAZO", estilo_th), Paragraph("P.U.", estilo_th), Paragraph("IMPORTE", estilo_th),
    ]]
    col_widths = [40, 60, 192, 55, 55, 65, 85]

    for _, row in df_limpio.iterrows():
        cant_val = int(row['Cantidad']) if pd.notna(row['Cantidad']) else 0
        pu_val = float(row['P.U. (Inc. IGV)']) if pd.notna(row['P.U. (Inc. IGV)']) else 0.0
        imp_val = float(row['Importe Total']) if pd.notna(row['Importe Total']) else 0.0
        prod_data.append([
            Paragraph(str(cant_val), estilo_td_center),
            Paragraph(str(row['Código']) if pd.notna(row['Código']) else "", estilo_td_center),
            Paragraph(str(row['Descripción']) if pd.notna(row['Descripción']) else "", estilo_td_left),
            Paragraph(str(row['Marca']) if pd.notna(row['Marca']) else "", estilo_td_center),
            Paragraph(str(row['Plazo Entrega']) if pd.notna(row['Plazo Entrega']) else "", estilo_td_center),
            Paragraph(f"S/ {pu_val:,.2f}", estilo_td_right),
            Paragraph(f"S/ {imp_val:,.2f}", estilo_td_right),
        ])

    t_prod = Table(prod_data, colWidths=col_widths)
    t_prod.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), COLOR_PRINCIPAL),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('ROUNDEDCORNERS', [6, 6, 6, 6]),
    ]))
    elements.append(t_prod)

    watermark_path = None
    if os.path.exists("logo.png"):
        try:
            img_pil = PILImage.open("logo.png").convert("RGBA")
            alpha = PILImage.eval(img_pil.split()[3], lambda a: int(a * 0.15))
            img_pil.putalpha(alpha)
            watermark_path = "temp_watermark.png"
            img_pil.save(watermark_path)
        except:
            pass

    sello_path_proc = None
    if os.path.exists("sello.png"):
        try:
            sello_pil = PILImage.open("sello.png").convert("RGBA")
            new_data = [
                (255, 255, 255, 0) if (item[0] > 220 and item[1] > 220 and item[2] > 220) else item
                for item in sello_pil.getdata()
            ]
            sello_pil.putdata(new_data)
            sello_path_proc = "temp_sello_transparente.png"
            sello_pil.save(sello_path_proc)
        except:
            pass

    def dibujar_fondo_y_decoraciones(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(COLOR_FONDO_SUAVE)
        canvas.rect(0, 0, 612, 792, fill=1, stroke=0)
        canvas.setFillColor(COLOR_PRINCIPAL)
        canvas.rect(0, 721, 612, 71, fill=1, stroke=0)
        canvas.setFillColor(COLOR_SECUNDARIO)
        canvas.rect(0, 717, 612, 4, fill=1, stroke=0)
        canvas.setFillColor(colors.white)
        canvas.setFont("Helvetica-Bold", 10)
        canvas.drawString(30, 765, "BRUSELAS GROUP EIRL")
        canvas.setFont("Helvetica", 8)
        canvas.drawString(30, 745, "PROPUESTA ECONÓMICA Y COMERCIAL")
        canvas.drawRightString(582, 755, "■ f: /BruselasGroup   |   ■ WA: +51 917 386 419   |   ■ IG: @BruselasGroup   |   ■ TK: @BruselasEIRL")
        canvas.setFillColor(COLOR_SECUNDARIO)
        canvas.rect(0, 35, 612, 3, fill=1, stroke=0)
        canvas.setFillColor(COLOR_PRINCIPAL)
        canvas.rect(0, 0, 612, 35, fill=1, stroke=0)
        canvas.setFillColor(colors.white)
        canvas.setFont("Helvetica-Bold", 8)
        canvas.drawCentredString(306, 13, "CAL. FRANCISCO VIDAL DE LAOS NRO. 686 URB. LA VIÑA LIMA - LIMA - SAN LUIS - 917386419 - www.ventasschag.com")
        if watermark_path and os.path.exists(watermark_path):
            try:
                canvas.drawImage(watermark_path, 106, 230, width=400, height=400, mask='auto', preserveAspectRatio=True)
            except:
                pass
        canvas.restoreState()

    subtotal = importe_total_general / 1.18
    igv = importe_total_general - subtotal

    def dibujar_elementos_fijos(canvas, doc):
        canvas.saveState()
        estilo_c_label = ParagraphStyle('CL', fontName='Helvetica-BoldOblique', fontSize=6, leading=9)
        estilo_c_val = ParagraphStyle('CV', fontName='Helvetica-Oblique', fontSize=6, leading=9)
        estilo_letras = ParagraphStyle('LC', fontName='Helvetica-Oblique', fontSize=9, leading=12)
        estilo_tot_lbl = ParagraphStyle('TL', fontName='Helvetica-Bold', fontSize=9, leading=12, textColor=colors.white, alignment=0)
        estilo_tot_val = ParagraphStyle('TV', fontName='Helvetica-Bold', fontSize=9, leading=12, alignment=2)

        cond_rows = [
            [Paragraph("TIEMPO ENTREGA", estilo_c_label), Paragraph(f": {tiempo_entrega}", estilo_c_val)],
            [Paragraph("RAZÓN SOCIAL", estilo_c_label), Paragraph(": Bruselas Group EIRL", estilo_c_val)],
            [Paragraph("FORMA DE PAGO", estilo_c_label), Paragraph(f": {forma_pago}", estilo_c_val)],
            [Paragraph("MONEDA", estilo_c_label), Paragraph(f": {moneda}", estilo_c_val)],
            [Paragraph("VALIDEZ DE OFERTA", estilo_c_label), Paragraph(f": {validez}", estilo_c_val)],
            [Paragraph("GARANTÍA", estilo_c_label), Paragraph(f": {garantia}", estilo_c_val)],
            [Paragraph("EJECUTIVO DE VENTAS", estilo_c_label), Paragraph(f": {ejecutivo}", estilo_c_val)],
        ]
        t_cond_pdf = Table(cond_rows, colWidths=[120, 210])
        t_cond_pdf.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('TOPPADDING', (0, 0), (-1, -1), 1),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 1),
            ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ]))

        tot_rows = [
            [Paragraph("IMPORTE", estilo_tot_lbl), Paragraph(f"S/ {subtotal:,.2f}", estilo_tot_val)],
            [Paragraph("IGV", estilo_tot_lbl), Paragraph(f"S/ {igv:,.2f}", estilo_tot_val)],
            [Paragraph("TOTAL", estilo_tot_lbl), Paragraph(f"S/ {importe_total_general:,.2f}", estilo_tot_val)],
        ]
        t_tot_pdf = Table(tot_rows, colWidths=[90, 132])
        t_tot_pdf.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, 1), COLOR_PRINCIPAL),
            ('BACKGROUND', (0, 2), (0, 2), COLOR_SECUNDARIO),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
            ('GRID', (0, 0), (-1, -1), 0.5, COLOR_PRINCIPAL),
            ('ROUNDEDCORNERS', [8, 8, 8, 8]),
        ]))

        master_top_row = Table([[t_cond_pdf, t_tot_pdf]], colWidths=[330, 222])
        master_top_row.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('LEFTPADDING', (0, 0), (-1, -1), 0),
            ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ]))
        master_top_row.wrapOn(canvas, 552, 100)
        master_top_row.drawOn(canvas, 30, 160)

        t_let_pdf = Table([[Paragraph(f"<b>SON:</b> &nbsp; {monto_en_letras}", estilo_letras)]], colWidths=[552])
        t_let_pdf.setStyle(TableStyle([
            ('BOX', (0, 0), (-1, -1), 0.5, COLOR_PRINCIPAL),
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#F9F9F9")),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('LEFTPADDING', (0, 0), (-1, -1), 6),
            ('ROUNDEDCORNERS', [8, 8, 8, 8]),
        ]))
        t_let_pdf.wrapOn(canvas, 552, 40)
        t_let_pdf.drawOn(canvas, 30, 48)

        if sello_path_proc and os.path.exists(sello_path_proc):
            try:
                canvas.drawImage(sello_path_proc, 365, 120, width=165, height=75, mask='auto', preserveAspectRatio=True)
            except:
                pass
        canvas.setStrokeColor(COLOR_SECUNDARIO)
        canvas.setLineWidth(0.7)
        canvas.line(360, 117, 552, 117)
        canvas.setFillColor(COLOR_OSCURO_TEXTO)
        canvas.setFont("Helvetica-Bold", 8)
        canvas.drawCentredString(456, 106, "BRUSELAS GROUP EIRL")
        canvas.setFont("Helvetica", 7)
        canvas.drawCentredString(456, 96, "RUC: 20611576456")
        canvas.drawCentredString(456, 86, "SAN LUIS - LIMA - LIMA")
        canvas.restoreState()

    def on_page(canvas, doc):
        dibujar_fondo_y_decoraciones(canvas, doc)
        dibujar_elementos_fijos(canvas, doc)

    doc.build(elements, onFirstPage=on_page, onLaterPages=on_page)

    for p in (watermark_path, sello_path_proc):
        if p and os.path.exists(p):
            try:
                os.remove(p)
            except:
                pass

    buffer.seek(0)
    return buffer

st.markdown("---")

pdf_file = generar_pdf(nro_cotizacion_actual)
nombre_archivo_pdf = f"Cotizacion_{nro_cotizacion_actual}.pdf"

col_b1, col_b2 = st.columns([2, 1])
with col_b1:
    clicked = st.download_button(
        label="📥 Descargar PDF",
        data=pdf_file,
        file_name=nombre_archivo_pdf,
        mime="application/pdf",
        type="primary",
    )
    if clicked:
        st.session_state.nro_secuencial = incrementar_y_guardar_correlativo()
        st.rerun()
with col_b2:
    if st.button("🔄 Siguiente N°"):
        st.session_state.nro_secuencial = incrementar_y_guardar_correlativo()
        st.rerun()
