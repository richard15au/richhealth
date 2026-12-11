"""Generate a synthetic lab report PDF (no real patient data). Run: python samples/make_sample_pdf.py"""
lines = ["RichHealth Pathology - SAMPLE (synthetic data)", "Patient: Sam Example   DOB: 1988-04-12",
         "Test               Result   Unit    Reference",
         "Hemoglobin         10.9     g/dL    13.0 - 17.0",
         "White cell count   6.2      x10^9/L 4.0 - 11.0",
         "Fasting glucose    6.4      mmol/L  3.9 - 5.5",
         "LDL cholesterol    3.9      mmol/L  < 3.4",
         "Vitamin D          48       nmol/L  50 - 150"]
text = "BT /F1 12 Tf 50 780 Td 18 TL " + " ".join(f"({l}) Tj T*" for l in lines) + " ET"
objs = ["<< /Type /Catalog /Pages 2 0 R >>", "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(text)} >>\nstream\n{text}\nendstream", "<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>"]
out, offs = "%PDF-1.4\n", []
for i, o in enumerate(objs, 1):
    offs.append(len(out)); out += f"{i} 0 obj\n{o}\nendobj\n"
x = len(out)
out += f"xref\n0 {len(objs)+1}\n0000000000 65535 f \n" + "".join(f"{o:010d} 00000 n \n" for o in offs)
out += f"trailer\n<< /Size {len(objs)+1} /Root 1 0 R >>\nstartxref\n{x}\n%%EOF"
open("samples/sample-lab-report.pdf", "w").write(out)
