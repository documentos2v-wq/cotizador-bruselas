# 1. Cuadro SON (arriba del pie azul, bien separado)
        t_let = Table([[Paragraph(f"<b>SON:</b> &nbsp; {monto_en_letras}", estilo_letras)]], colWidths=[552])
        t_let.setStyle(
            TableStyle(
                [
                    ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#666666")),
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F9F9F9")),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        t_let.wrapOn(canvas, 552, 28)
        t_let.drawOn(canvas, 30, 44)

        # 2. Condiciones (izquierda) + Totales (derecha), por encima de y=122
        master_top = Table([[t_cond_pdf, t_tot_pdf]], colWidths=[320, 232])
        master_top.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
        master_top.wrapOn(canvas, 552, 115)
        master_top.drawOn(canvas, 30, 128)

        # 3. Sello y firma solo en el cuadrante inferior derecho, sin invadir totales
        if sello_path_proc and os.path.exists(sello_path_proc):
            try:
                canvas.drawImage(sello_path_proc, 395, 76, width=135, height=44, mask="auto", preserveAspectRatio=True)
            except Exception:
                pass

        canvas.setStrokeColor(colors.HexColor("#003366"))
        canvas.setLineWidth(0.6)
        canvas.line(380, 74, 580, 74)
