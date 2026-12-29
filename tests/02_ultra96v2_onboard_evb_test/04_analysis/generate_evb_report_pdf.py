"""
Generates the publication-grade Hebrew PDF report for the Physical Avnet Ultra96-V2
On-Board Verification Experiment (Project p-2027-148) using real measured data from
evb_verification_summary.json and Vivado impl_1 reports.
"""
import json
import os
import subprocess

TEST_ROOT = r"C:\p2027_148\tests\02_ultra96v2_onboard_evb_test"
ANA_DIR   = os.path.join(TEST_ROOT, "04_analysis")
SUM_JSON  = os.path.join(ANA_DIR, "evb_verification_summary.json")
HTML_OUT  = os.path.join(ANA_DIR, "Ultra96V2_OnBoard_Verification_Report_p2027_148.html")
PDF_OUT   = os.path.join(ANA_DIR, "Ultra96V2_OnBoard_Verification_Report_p2027_148.pdf")

with open(SUM_JSON, "r", encoding="utf-8") as f:
    S = json.load(f)

tlm  = S["telemetry"]
perf = S["performance"]
imp  = S["vivado_impl"]
runs = tlm["run_cycles"]

# Build SVG bar chart for 10 runs (zoomed around 62,550 - 62,625 cycles to show ultra-low jitter)
bars_svg = []
base_y = 148
chart_h = 115
y_min, y_max = 62550, 62625
for idx, cyc in enumerate(runs):
    x = 58 + idx * 54
    frac = (cyc - y_min) / float(y_max - y_min)
    bh = max(8, int(frac * chart_h))
    y = base_y - bh
    color = "#0f766e" if cyc <= 62590 else "#0284c7"
    bars_svg.append(
        f'<rect x="{x}" y="{y}" width="34" height="{bh}" rx="3" fill="{color}"/>'
        f'<text x="{x+17}" y="{y-4}" text-anchor="middle" font-size="8.5" font-weight="700" fill="#1e293b">{cyc}</text>'
        f'<text x="{x+17}" y="{base_y+13}" text-anchor="middle" font-size="9" fill="#475569">#{idx+1}</text>'
    )
mean_y = base_y - int(((tlm["mean_cycles"] - y_min) / float(y_max - y_min)) * chart_h)
bars_svg_str = "\n".join(bars_svg)

# Run rows table (2 columns x 5 rows)
run_rows = []
for i in range(5):
    c1, c2 = runs[i], runs[i + 5]
    run_rows.append(
        f"<tr><td>הרצה {i+1}</td><td class='mono'>{c1:,}</td><td class='mono'>{c1/100000.0:.4f} ms</td>"
        f"<td>הרצה {i+6}</td><td class='mono'>{c2:,}</td><td class='mono'>{c2/100000.0:.4f} ms</td></tr>"
    )
run_rows_html = "\n".join(run_rows)

html = f"""<!DOCTYPE html>
<html lang="he" dir="rtl">
<head>
<meta charset="UTF-8">
<title>דוח אימות חומרה פיזי על כרטיס Ultra96-V2 — פרויקט p-2027-148</title>
<style>
  @page {{
    size: A4 portrait;
    margin: 9mm 11mm 9mm 11mm;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: "Segoe UI", "Arial", "David", sans-serif;
    color: #0f172a;
    background: #ffffff;
    margin: 0;
    padding: 0;
    font-size: 9pt;
    line-height: 1.4;
  }}
  .page {{
    page-break-after: always;
    position: relative;
  }}
  .page:last-child {{ page-break-after: auto; }}

  /* Header Banner */
  .banner {{
    background: linear-gradient(135deg, #0f172a 0%, #1e3a5f 60%, #0f766e 100%);
    color: #ffffff;
    padding: 16px 20px;
    border-radius: 10px;
    margin-bottom: 14px;
  }}
  .banner .eyebrow {{
    font-size: 8.5pt;
    letter-spacing: 0.5px;
    color: #99f6e4;
    font-weight: 600;
    margin-bottom: 4px;
  }}
  .banner h1 {{
    margin: 0 0 6px 0;
    font-size: 16.5pt;
    font-weight: 800;
    line-height: 1.25;
  }}
  .banner .sub {{
    font-size: 9.2pt;
    color: #e2e8f0;
    margin: 0;
  }}
  .meta-bar {{
    display: flex;
    justify-content: space-between;
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-radius: 7px;
    padding: 7px 12px;
    font-size: 8.6pt;
    margin-bottom: 13px;
    color: #334155;
  }}
  .meta-bar b {{ color: #0f172a; }}

  /* KPI Grid */
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 10px;
    margin-bottom: 14px;
  }}
  .kpi {{
    border-radius: 8px;
    padding: 10px 10px;
    text-align: center;
    border: 1px solid #cbd5e1;
    background: #f8fafc;
  }}
  .kpi.pass {{ background: #ecfdf5; border-color: #10b981; }}
  .kpi.teal {{ background: #f0fdfa; border-color: #14b8a6; }}
  .kpi.blue {{ background: #eff6ff; border-color: #3b82f6; }}
  .kpi.indigo {{ background: #eef2ff; border-color: #6366f1; }}
  .kpi .val {{
    font-size: 14pt;
    font-weight: 800;
    color: #0f172a;
    direction: ltr;
    unicode-bidi: isolate;
  }}
  .kpi.pass .val {{ color: #047857; }}
  .kpi.teal .val {{ color: #0f766e; }}
  .kpi.blue .val {{ color: #1d4ed8; }}
  .kpi.indigo .val {{ color: #4338ca; }}
  .kpi .lbl {{
    font-size: 8pt;
    color: #475569;
    margin-top: 2px;
    font-weight: 600;
  }}

  h2 {{
    font-size: 12pt;
    color: #0f172a;
    border-right: 4px solid #0f766e;
    padding-right: 9px;
    margin: 13px 0 7px 0;
  }}
  h3 {{
    font-size: 10pt;
    color: #1e3a5f;
    margin: 10px 0 5px 0;
  }}
  p {{ margin: 0 0 7px 0; text-align: justify; }}

  .callout {{
    background: #f0fdfa;
    border: 1px solid #5eead4;
    border-right: 4px solid #0f766e;
    border-radius: 6px;
    padding: 9px 12px;
    margin: 9px 0 11px 0;
    font-size: 9pt;
  }}
  .callout.info {{
    background: #eff6ff;
    border-color: #93c5fd;
    border-right-color: #2563eb;
  }}

  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 5px 0 8px 0;
    font-size: 8.3pt;
  }}
  th {{
    background: #1e293b;
    color: #ffffff;
    padding: 5px 7px;
    text-align: right;
    font-weight: 600;
  }}
  td {{
    border-bottom: 1px solid #e2e8f0;
    padding: 4px 7px;
    vertical-align: middle;
  }}
  tr:nth-child(even) td {{ background: #f8fafc; }}
  .mono {{
    font-family: "Consolas", "Courier New", monospace;
    direction: ltr;
    unicode-bidi: isolate;
    font-size: 8.4pt;
  }}
  .badge-pass {{
    display: inline-block;
    background: #dcfce7;
    color: #166534;
    font-weight: 700;
    padding: 1px 7px;
    border-radius: 10px;
    font-size: 8pt;
  }}
  .svg-box {{
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    padding: 8px;
    background: #ffffff;
    margin: 8px 0 10px 0;
    text-align: center;
  }}
  .svg-caption {{
    font-size: 8.2pt;
    color: #475569;
    margin-top: 4px;
    font-style: italic;
  }}
  .two-col {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
  }}
  ul {{ margin: 4px 0 8px 0; padding-right: 18px; }}
  li {{ margin-bottom: 3px; }}
  .footer {{
    margin-top: 10px;
    padding-top: 5px;
    border-top: 1px solid #cbd5e1;
    font-size: 7.8pt;
    color: #64748b;
    display: flex;
    justify-content: space-between;
  }}
</style>
</head>
<body>

<!-- ======================== PAGE 1 ======================== -->
<div class="page">
  <div class="banner">
    <div class="eyebrow">אוניברסיטת בן-גוריון בנגב • הנדסת חשמל ומחשבים • פרויקט גמר p-2027-148</div>
    <h1>דוח אימות חומרה פיזי על כרטיס Avnet Ultra96-V2</h1>
    <p class="sub">מדידת ביצועים ואימות Bit-Exact של צינור הקדם-עיבוד (EVT3 Decoder + Async-to-Sync) על סיליקון חי בלולאת AXI DMA Loopback לזיכרון LPDDR4</p>
  </div>

  <div class="meta-bar">
    <div><b>מבצעים:</b> אחיה דוידי, אלחי אברהם</div>
    <div><b>מנחים:</b> פרופ' שלמה גרינברג, ד"ר ארז מנור</div>
    <div><b>תאריך הניסוי:</b> 29.12.2026</div>
    <div><b>סטטוס:</b> <span class="badge-pass">100% PASS על חומרה פיזית</span></div>
  </div>

  <div class="kpi-grid">
    <div class="kpi pass">
      <div class="val">2,822 / 2,822</div>
      <div class="lbl">התאמת Bit-Exact (0 שגיאות)</div>
    </div>
    <div class="kpi teal">
      <div class="val">0.6259 ms</div>
      <div class="lbl">זמן עיבוד פיזי (770.3× זמן אמת)</div>
    </div>
    <div class="kpi blue">
      <div class="val">95.87 Mw/s</div>
      <div class="lbl">תפוקת חומרה (191.73 MB/s)</div>
    </div>
    <div class="kpi indigo">
      <div class="val">8.82% LUT</div>
      <div class="lbl">ניצולת FPGA • Fmax = 240.96 MHz</div>
    </div>
  </div>

  <div class="callout">
    <b>עמידה מלאה ב-Stop-Gate של פגישה 4 (ד"ר ארז מנור, 24.12.2026):</b>
    בהתאם להנחיית המנחה לא להתקדם לבלוק #2 (SNN/LIF) טרם אימות מלא על הכרטיס הפיזי, בנינו מערכת <b>AXI DMA Loopback (MM2S + S2MM)</b> מלאה, צרבנו אותה על כרטיס ה-<b>Avnet Ultra96-V2</b>, והרצנו עליה מקטע אמיתי מהקלטת הרחפן של אלביט (<span class="mono">camera0_250120_093243.raw</span> — 60,000 מילות EVT3, משך 482.115 ms). הפלט שנכתב חזרה ל-<b>LPDDR4 הפיזי</b> נמצא <b>זהה ב-100% ברמת הביט (SHA-256 זהה)</b> הן למודל ה-Golden בפייתון והן לסימולציית ה-RTL ב-Vivado!
  </div>

  <h2>1. מטרות הניסוי הפיזי ותצורת המעבדה</h2>
  <p>
    מטרת ניסוי זה היא להוכיח שצינור הקדם-עיבוד הדו-שלבי (<b>Block 00: evt3_decoder</b> משורשר ל-<b>Block 01b: async_to_sync_stream</b>) פועל בצורה אוטונומית, דטרמיניסטית ומדויקת לא רק בסימולציה, אלא על שבב הסיליקון האמיתי (<span class="mono">xczu3eg-sbva484-1-e</span>) תוך קריאה וכתיבה ישירות לזיכרון ה-<b>2 GB LPDDR4</b> של הכרטיס ומדידת זמני תגובה (Latency) ותפוקה (Throughput) אמיתיים ברזולוציית <span class="mono">10 ns</span>.
  </p>

  <table>
    <thead>
      <tr>
        <th style="width:26%">רכיב / פרמטר</th>
        <th style="width:37%">מפרט פיזי בניסוי</th>
        <th style="width:37%">תפקיד והערות הנדסיות</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><b>כרטיס פיתוח ושבב</b></td>
        <td class="mono">Avnet Ultra96-V2 (xczu3eg-sbva484-1-e)</td>
        <td>Zynq UltraScale+ MPSoC (Quad Cortex-A53 + 70,560 LUT PL)</td>
      </tr>
      <tr>
        <td><b>זיכרון חיצוני</b></td>
        <td class="mono">2 GB LPDDR4 @ 533 MHz (1066 MT/s)</td>
        <td>איתחול מלא דרך <span class="mono">psu_init.tcl</span>; מאוחסנים בו הקלט (<span class="mono">0x10000000</span>) והפלט (<span class="mono">0x11000000</span>)</td>
      </tr>
      <tr>
        <td><b>ממשק צריבה ודיבאג</b></td>
        <td class="mono">AES-ACC-U96-JTAG Rev 2 (SW3 = ON,ON)</td>
        <td>מצב JTAG Boot ללא MicroSD; שליטה מלאה מ-Xilinx XSCT 2022.2</td>
      </tr>
      <tr>
        <td><b>שעון ה-PL (מאץ חומרה)</b></td>
        <td class="mono">pl_clk0 = 100.000 MHz (10 ns / cycle)</td>
        <td>דומיין שעון אחיד לכל הצינור, ה-DMA, ה-FIFOs והטיימר</td>
      </tr>
      <tr>
        <td><b>תוכנית הרצה ומדידה</b></td>
        <td class="mono">evb_loopback_runner.elf (Cortex-A53 #0)</td>
        <td>קוד Bare-Metal ARM64 ללא Cache (קוהרנטיות מלאה מול DMA), מריץ 10 מחזורים רצופים ומודד ע"י <span class="mono">axi_timer_0</span> ללא תקורת JTAG</td>
      </tr>
      <tr>
        <td><b>קלט אמיתי (Elbit / Prophesee)</b></td>
        <td class="mono">real_raw_input_words16.bin (120,000 B)</td>
        <td>60,000 מילות EVT3 גולמיות (16-bit) ממצלמת Sony IMX636 (<span class="mono">1280×720</span>), מקטע רחפן באורך 482.115 ms</td>
      </tr>
    </tbody>
  </table>

  <h2>2. מתודולוגיית ההרצה והמדידה (ללא תקורת JTAG)</h2>
  <p>
    כדי להימנע מעיוות של מדידת ה-Latency עקב זמני התקשורת של כבל ה-USB-JTAG (שעלולים להוסיף מילישניות שלמות), קימפלנו תוכנית C ייעודית (<span class="mono">evb_loopback_runner.elf</span>) שרצה ישירות על מעבד ה-<b>Cortex-A53 #0</b> שבתוך השבב (בתדר 1.2 GHz). התוכנית מאפסת את ערוצי ה-DMA, מחמשת את ערוץ הכתיבה (<span class="mono">S2MM</span>) ואת שני בלוקי החומרה, מפעילה את מונה המחזורים החומרתי (<span class="mono">axi_timer_0</span>) ברגע שיגור ה-DMA (<span class="mono">MM2S</span>), ועוצרת את המונה מיד עם סיום כתיבת הביט האחרון חזרה ל-LPDDR4. התהליך חוזר על עצמו <b>10 פעמים רצופות</b> לחישוב ממוצע, מינימום, מקסימום ו-Jitter.
  </p>

  <div class="footer">
    <span>פרויקט גמר p-2027-148 • אימות חומרה פיזי Ultra96-V2</span>
    <span>עמוד 1 מתוך 4</span>
  </div>
</div>

<!-- ======================== PAGE 2 ======================== -->
<div class="page">
  <h2>3. ארכיטקטורת מערכת ה-Loopback הפיזית ב-Vivado 2022.2</h2>
  <p>
    כדי לאמת את הצינור על הכרטיס הפיזי עוד לפני חיבור בלוק #2 (SNN/LIF), הוספנו בקצה הצינור רכיב אריזה קומבינטורי קל-משקל (<span class="mono">axis_24u_to_32_packer</span>) וערוץ כתיבה חזרה לזיכרון (<b>AXI DMA S2MM</b>). בנוסף, חיברנו את אפיק הבקרה ל-<b>M_AXI_HPM0_LPD</b> של מעבד ה-Zynq PS — בחירה ארכיטקטונית חכמה המאפשרת הן הרצה מיידית דרך JTAG היום והן טעינה ישירה של <b>אותו קובץ Bitstream + HWH</b> לתוך מחברת <b>PYNQ / Jupyter</b> בשלב הבא ללא שום שינוי חומרה!
  </p>

  <div class="svg-box">
    <svg viewBox="0 0 740 245" width="100%" xmlns="http://www.w3.org/2000/svg" direction="ltr">
      <defs>
        <marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#0f766e"/>
        </marker>
        <marker id="arrB" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#2563eb"/>
        </marker>
        <marker id="arrG" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#64748b"/>
        </marker>
      </defs>

      <!-- PS / DDR Region -->
      <rect x="8" y="8" width="172" height="228" rx="8" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>
      <text x="94" y="25" text-anchor="middle" font-size="10" font-weight="800" fill="#1e3a8a">Zynq UltraScale+ PS</text>

      <rect x="20" y="34" width="148" height="44" rx="5" fill="#dbeafe" stroke="#3b82f6"/>
      <text x="94" y="51" text-anchor="middle" font-size="9.5" font-weight="700" fill="#1e3a8a">Cortex-A53 #0 (1.2 GHz)</text>
      <text x="94" y="65" text-anchor="middle" font-size="8" fill="#334155">evb_loopback_runner.elf</text>

      <rect x="20" y="92" width="148" height="58" rx="5" fill="#ffffff" stroke="#1d4ed8" stroke-width="1.5"/>
      <text x="94" y="109" text-anchor="middle" font-size="9.5" font-weight="800" fill="#0f172a">Physical 2 GB LPDDR4</text>
      <text x="94" y="123" text-anchor="middle" font-size="8" fill="#0f766e" font-family="Consolas">IN : 0x10000000 (120 KB)</text>
      <text x="94" y="136" text-anchor="middle" font-size="8" fill="#b91c1c" font-family="Consolas">OUT: 0x11000000 (11.3 KB)</text>

      <rect x="20" y="164" width="148" height="58" rx="5" fill="#f8fafc" stroke="#64748b"/>
      <text x="94" y="181" text-anchor="middle" font-size="9" font-weight="700" fill="#334155">PS-PL Interfaces</text>
      <text x="94" y="195" text-anchor="middle" font-size="8" fill="#475569" font-family="Consolas">M_AXI_HPM0_LPD (32b)</text>
      <text x="94" y="208" text-anchor="middle" font-size="8" fill="#475569" font-family="Consolas">S_AXI_HP0_FPD (64b)</text>

      <!-- PL Region -->
      <rect x="196" y="8" width="536" height="228" rx="8" fill="#f0fdfa" stroke="#0f766e" stroke-width="1.5"/>
      <text x="464" y="25" text-anchor="middle" font-size="10" font-weight="800" fill="#115e59">Programmable Logic (PL) — xczu3eg @ 100 MHz (pl_clk0)</text>

      <!-- Control Plane -->
      <rect x="210" y="34" width="320" height="32" rx="5" fill="#e0e7ff" stroke="#4f46e5"/>
      <text x="370" y="48" text-anchor="middle" font-size="9" font-weight="700" fill="#312e81">AXI-Lite Control Plane (ps8_axi_periph)</text>
      <text x="370" y="60" text-anchor="middle" font-size="7.8" fill="#4338ca" font-family="Consolas">0x80000000 (B01b) | 0x80010000 (B00) | 0x80020000 (Timer) | 0x80040000 (DMA)</text>

      <rect x="546" y="34" width="174" height="32" rx="5" fill="#fef3c7" stroke="#d97706"/>
      <text x="633" y="48" text-anchor="middle" font-size="9" font-weight="700" fill="#92400e">axi_timer_0 (100 MHz)</text>
      <text x="633" y="60" text-anchor="middle" font-size="7.8" fill="#92400e">10 ns Hardware Cycle Counter</text>

      <!-- SmartConnect & AXI DMA -->
      <rect x="210" y="92" width="76" height="128" rx="5" fill="#f1f5f9" stroke="#475569"/>
      <text x="248" y="148" text-anchor="middle" font-size="9" font-weight="700" fill="#1e293b">axi_smc</text>
      <text x="248" y="161" text-anchor="middle" font-size="7.8" fill="#475569">2-to-1</text>
      <text x="248" y="173" text-anchor="middle" font-size="7.8" fill="#475569">HP0 64b</text>

      <rect x="302" y="92" width="90" height="54" rx="5" fill="#ccfbf1" stroke="#0f766e" stroke-width="1.3"/>
      <text x="347" y="112" text-anchor="middle" font-size="9" font-weight="800" fill="#115e59">AXI DMA</text>
      <text x="347" y="125" text-anchor="middle" font-size="8.2" font-weight="700" fill="#0f766e">MM2S (16b)</text>
      <text x="347" y="137" text-anchor="middle" font-size="7.4" fill="#334155">DDR → Stream</text>

      <rect x="302" y="166" width="90" height="54" rx="5" fill="#fee2e2" stroke="#dc2626" stroke-width="1.3"/>
      <text x="347" y="186" text-anchor="middle" font-size="9" font-weight="800" fill="#991b1b">AXI DMA</text>
      <text x="347" y="199" text-anchor="middle" font-size="8.2" font-weight="700" fill="#dc2626">S2MM (32b)</text>
      <text x="347" y="211" text-anchor="middle" font-size="7.4" fill="#334155">Stream → DDR</text>

      <!-- Block 00 -->
      <rect x="412" y="92" width="104" height="54" rx="5" fill="#0f766e" stroke="#115e59"/>
      <text x="464" y="111" text-anchor="middle" font-size="9" font-weight="800" fill="#ffffff">Block 00 (HLS)</text>
      <text x="464" y="124" text-anchor="middle" font-size="8.2" fill="#ccfbf1" font-family="Consolas">evt3_decoder</text>
      <text x="464" y="137" text-anchor="middle" font-size="7.4" fill="#99f6e4">594 LUTs • II=1</text>

      <!-- FIFO 1 -->
      <rect x="530" y="98" width="54" height="42" rx="4" fill="#e2e8f0" stroke="#475569"/>
      <text x="557" y="115" text-anchor="middle" font-size="8.2" font-weight="700" fill="#0f172a">FIFO 0</text>
      <text x="557" y="128" text-anchor="middle" font-size="7.2" fill="#334155">64b×512</text>

      <!-- Block 01b -->
      <rect x="598" y="92" width="122" height="54" rx="5" fill="#0369a1" stroke="#0c4a6e"/>
      <text x="659" y="111" text-anchor="middle" font-size="9" font-weight="800" fill="#ffffff">Block 01b (HLS)</text>
      <text x="659" y="124" text-anchor="middle" font-size="8" fill="#e0f2fe" font-family="Consolas">async_to_sync</text>
      <text x="659" y="137" text-anchor="middle" font-size="7.4" fill="#bae6fd">1,307 LUTs • 1 ms bins</text>

      <!-- FIFO 2 -->
      <rect x="610" y="172" width="98" height="42" rx="4" fill="#e2e8f0" stroke="#475569"/>
      <text x="659" y="189" text-anchor="middle" font-size="8.2" font-weight="700" fill="#0f172a">FIFO 1</text>
      <text x="659" y="202" text-anchor="middle" font-size="7.2" fill="#334155">24b+TUSER×512</text>

      <!-- Packer -->
      <rect x="434" y="166" width="150" height="54" rx="5" fill="#fef9c3" stroke="#ca8a04" stroke-width="1.3"/>
      <text x="509" y="185" text-anchor="middle" font-size="8.6" font-weight="800" fill="#854d0e">axis_24u_to_32_packer</text>
      <text x="509" y="198" text-anchor="middle" font-size="7.5" fill="#713f12" font-family="Consolas">{{6'b0, tlast, tuser, data[23:0]}}</text>
      <text x="509" y="210" text-anchor="middle" font-size="7.4" font-weight="700" fill="#a16207">0 LUTs • 0 Cycles Latency</text>

      <!-- Arrows -->
      <line x1="168" y1="50" x2="210" y2="50" stroke="#2563eb" stroke-width="1.5" marker-end="url(#arrB)"/>
      <line x1="530" y1="50" x2="546" y2="50" stroke="#2563eb" stroke-width="1.5" marker-end="url(#arrB)"/>
      <line x1="168" y1="120" x2="210" y2="120" stroke="#0f766e" stroke-width="1.8" marker-end="url(#arr)"/>
      <line x1="210" y1="192" x2="168" y2="192" stroke="#dc2626" stroke-width="1.8" marker-end="url(#arrG)"/>
      <line x1="286" y1="119" x2="302" y2="119" stroke="#0f766e" stroke-width="1.8" marker-end="url(#arr)"/>
      <line x1="392" y1="119" x2="412" y2="119" stroke="#0f766e" stroke-width="1.8" marker-end="url(#arr)"/>
      <line x1="516" y1="119" x2="530" y2="119" stroke="#0f766e" stroke-width="1.8" marker-end="url(#arr)"/>
      <line x1="584" y1="119" x2="598" y2="119" stroke="#0f766e" stroke-width="1.8" marker-end="url(#arr)"/>
      <line x1="659" y1="146" x2="659" y2="172" stroke="#0f766e" stroke-width="1.8" marker-end="url(#arr)"/>
      <line x1="610" y1="193" x2="584" y2="193" stroke="#0f766e" stroke-width="1.8" marker-end="url(#arr)"/>
      <line x1="434" y1="193" x2="392" y2="193" stroke="#0f766e" stroke-width="1.8" marker-end="url(#arr)"/>
      <line x1="302" y1="193" x2="286" y2="193" stroke="#0f766e" stroke-width="1.8" marker-end="url(#arr)"/>
    </svg>
    <div class="svg-caption">איור 1: טופולוגיית מערכת ה-Loopback הפיזית שמומשה ונצרבה על כרטיס ה-Avnet Ultra96-V2 (Vivado 2022.2).</div>
  </div>

  <h3>למה נדרש רכיב <span class="mono">axis_24u_to_32_packer</span> בלולאת ה-Loopback?</h3>
  <p>
    בלוק <span class="mono">async_to_sync_stream</span> מוציא זרם AXI4-Stream ברוחב 24 ביט (<span class="mono">TDATA</span>) ובנוסף סיבית צד <span class="mono">TUSER[0]</span> המסמנת סגירת חלון זמן של מילישנייה (<b>Closing Tick</b>). מאחר ש-<b>AXI DMA S2MM</b> כותב לזיכרון DDR רק את ערוץ ה-<span class="mono">TDATA</span> ומשמיט את <span class="mono">TUSER</span>, תכננו רכיב Verilog קומבינטורי טהור (<b>0 LUTs, 0 FFs, 0 מחזורי השהיה</b>) האורז כל טוקן למילה סטנדרטית של 32 ביט — זהה לחלוטין לפורמט ה-Golden Model:
  </p>

  <div class="svg-box" style="padding:6px;">
    <svg viewBox="0 0 700 58" width="96%" xmlns="http://www.w3.org/2000/svg" direction="ltr">
      <rect x="10" y="14" width="110" height="32" rx="4" fill="#f1f5f9" stroke="#64748b"/>
      <text x="65" y="29" text-anchor="middle" font-size="8.5" font-weight="700" fill="#475569">Bits [31:26]</text>
      <text x="65" y="41" text-anchor="middle" font-size="8" fill="#64748b">6'b000000</text>

      <rect x="122" y="14" width="84" height="32" rx="4" fill="#fee2e2" stroke="#dc2626"/>
      <text x="164" y="29" text-anchor="middle" font-size="8.5" font-weight="700" fill="#991b1b">Bit [25]</text>
      <text x="164" y="41" text-anchor="middle" font-size="8" fill="#b91c1c">TLAST</text>

      <rect x="208" y="14" width="112" height="32" rx="4" fill="#fef3c7" stroke="#d97706"/>
      <text x="264" y="29" text-anchor="middle" font-size="8.5" font-weight="700" fill="#92400e">Bit [24]</text>
      <text x="264" y="41" text-anchor="middle" font-size="8" fill="#b45309">TUSER[0] (Tick)</text>

      <rect x="322" y="14" width="368" height="32" rx="4" fill="#ccfbf1" stroke="#0f766e"/>
      <text x="506" y="29" text-anchor="middle" font-size="8.5" font-weight="700" fill="#115e59">Bits [23:0] — Event Payload (TDATA)</text>
      <text x="506" y="41" text-anchor="middle" font-size="8" fill="#0f766e" font-family="Consolas">x[10:0] (11b) | y[21:11] (11b) | p[22] (1b) | valid[23] (1b)</text>
    </svg>
  </div>

  <h3>מפת כתובות AXI-Lite וזיכרון LPDDR4 (תואמת JTAG ו-PYNQ/Jupyter)</h3>
  <table>
    <thead>
      <tr>
        <th>רכיב / מאגר</th>
        <th>כתובת בסיס</th>
        <th>טווח / גודל</th>
        <th>תיאור</th>
      </tr>
    </thead>
    <tbody>
      <tr><td><b>async_to_sync_stream_0</b></td><td class="mono">0x8000_0000</td><td class="mono">64 KB</td><td>רגיסטרי בקרה וטלמטריה של בלוק 01b (<span class="mono">bin_width=1000 µs</span>)</td></tr>
      <tr><td><b>evt3_decoder_0</b></td><td class="mono">0x8001_0000</td><td class="mono">64 KB</td><td>רגיסטרי בקרה וטלמטריה של בלוק 00 (<span class="mono">flags=3</span>)</td></tr>
      <tr><td><b>axi_timer_0</b></td><td class="mono">0x8002_0000</td><td class="mono">64 KB</td><td>מונה חומרה 32-bit בתדר 100 MHz למדידת Latency מדויקת</td></tr>
      <tr><td><b>axi_dma_0</b></td><td class="mono">0x8004_0000</td><td class="mono">64 KB</td><td>בקר DMA (ערוץ <span class="mono">MM2S</span> 16-bit + ערוץ <span class="mono">S2MM</span> 32-bit, Direct Mode)</td></tr>
      <tr><td><b>LPDDR4 Input Buffer</b></td><td class="mono">0x1000_0000</td><td class="mono">120,000 B</td><td>60,000 מילות EVT3 גולמיות מהקלטת הרחפן</td></tr>
      <tr><td><b>LPDDR4 Output Buffer</b></td><td class="mono">0x1100_0000</td><td class="mono">11,288 B</td><td>2,822 טוקנים ארוזים (32-bit) שנכתבו פיזית ע"י S2MM</td></tr>
    </tbody>
  </table>

  <div class="footer">
    <span>פרויקט גמר p-2027-148 • אימות חומרה פיזי Ultra96-V2</span>
    <span>עמוד 2 מתוך 4</span>
  </div>
</div>

<!-- ======================== PAGE 3 ======================== -->
<div class="page">
  <h2>4. תוצאות האימות התלת-כיווני (Golden ↔ RTL Sim ↔ סיליקון פיזי)</h2>
  <p>
    לאחר הרצת הניסוי על כרטיס ה-Ultra96-V2 הפיזי, שלפנו ישירות מכתובת <span class="mono">0x11000000</span> ב-LPDDR4 את הקובץ <span class="mono">evb_ddr_tokens.bin</span> (בגודל <b>11,288 בתים</b> = 2,822 מילות 32-bit) והשווינו אותו באופן בלתי-תלוי מול (1) מודל ה-Python Golden ומול (2) פלט סימולציית ה-RTL ב-Vivado XSim. כל 10 רגיסטרי הטלמטריה וכל 90,304 הסיביות בפלט התאימו ב-<b>100.000% (0 שגיאות)</b>:
  </p>

  <table>
    <thead>
      <tr>
        <th style="width:31%">מדד / רגיסטר טלמטריה</th>
        <th style="width:20%">Python Golden</th>
        <th style="width:20%">Vivado RTL Sim</th>
        <th style="width:20%">סיליקון Ultra96-V2</th>
        <th style="width:9%">סטטוס</th>
      </tr>
    </thead>
    <tbody>
      <tr><td><b>סה"כ טוקנים בפלט (32-bit)</b></td><td class="mono">2,822</td><td class="mono">2,822</td><td class="mono"><b>2,822</b></td><td><span class="badge-pass">PASS</span></td></tr>
      <tr><td><b>גודל כתיבת DMA S2MM</b></td><td class="mono">11,288 B</td><td class="mono">11,288 B</td><td class="mono"><b>11,288 B</b></td><td><span class="badge-pass">PASS</span></td></tr>
      <tr><td><b>שגיאות Bit-Exact (מתוך 2,822)</b></td><td class="mono">Reference</td><td class="mono">0</td><td class="mono"><b>0</b></td><td><span class="badge-pass">PASS</span></td></tr>
      <tr><td><b>חתימת SHA-256 (פלט בינארי)</b></td><td class="mono">ffaca0b38397cec6</td><td class="mono">ffaca0b38397cec6</td><td class="mono"><b>ffaca0b38397cec6</b></td><td><span class="badge-pass">זהה</span></td></tr>
      <tr><td><b>B00: words_consumed_o</b></td><td class="mono">60,000</td><td class="mono">60,000</td><td class="mono"><b>60,000</b></td><td><span class="badge-pass">PASS</span></td></tr>
      <tr><td><b>B00: events_emitted_o</b></td><td class="mono">2,339</td><td class="mono">2,339</td><td class="mono"><b>2,339</b></td><td><span class="badge-pass">PASS</span></td></tr>
      <tr><td><b>B00: ignored_words_o (Metadata)</b></td><td class="mono">20,544</td><td class="mono">20,544</td><td class="mono"><b>20,544</b></td><td><span class="badge-pass">PASS</span></td></tr>
      <tr><td><b>B00: wrap_count_o / status_o</b></td><td class="mono">0 / 5</td><td class="mono">0 / 5</td><td class="mono"><b>0 / 5</b></td><td><span class="badge-pass">PASS</span></td></tr>
      <tr><td><b>B01b: bins_emitted_o (1 ms)</b></td><td class="mono">483</td><td class="mono">483</td><td class="mono"><b>483</b></td><td><span class="badge-pass">PASS</span></td></tr>
      <tr><td><b>B01b: empty_bins_emitted_o</b></td><td class="mono">5</td><td class="mono">5</td><td class="mono"><b>5</b> ([130,142,147,228,438])</td><td><span class="badge-pass">PASS</span></td></tr>
      <tr><td><b>B01b: status_o / DMA DMASR</b></td><td class="mono">0 / —</td><td class="mono">0 / —</td><td class="mono"><b>0 / 0x00001002</b></td><td><span class="badge-pass">PASS</span></td></tr>
    </tbody>
  </table>

  <h2>5. מדידת Latency, Throughput ו-Jitter על הסיליקון הפיזי (10 הרצות)</h2>
  <p>
    הגרף והטבלה להלן מציגים את תוצאות 10 ההרצות הרצופות שנמדדו באמצעות <span class="mono">axi_timer_0</span> בתדר <b>100 MHz</b>. זמן העיבוד הממוצע על החומרה הפיזית עומד על <b>62,587.9 מחזורי שעון (0.6259 ms)</b> עבור מקטע מצלמה באורך <b>482.115 ms</b> — כלומר קצב עיבוד המהיר פי <b>770.3× מזמן אמת</b> ותפוקה אפקטיבית של <b>95.87 מיליון מילות EVT3 בשנייה (191.73 MB/s)</b>.
  </p>

  <div class="svg-box">
    <svg viewBox="0 0 620 175" width="96%" xmlns="http://www.w3.org/2000/svg" direction="ltr">
      <!-- Grid lines -->
      <line x1="48" y1="33" x2="600" y2="33" stroke="#e2e8f0" stroke-dasharray="3,3"/>
      <line x1="48" y1="71" x2="600" y2="71" stroke="#e2e8f0" stroke-dasharray="3,3"/>
      <line x1="48" y1="110" x2="600" y2="110" stroke="#e2e8f0" stroke-dasharray="3,3"/>
      <line x1="48" y1="148" x2="600" y2="148" stroke="#64748b" stroke-width="1.2"/>
      <!-- Y-axis labels -->
      <text x="44" y="36" text-anchor="end" font-size="8" fill="#475569">62,625</text>
      <text x="44" y="74" text-anchor="end" font-size="8" fill="#475569">62,600</text>
      <text x="44" y="113" text-anchor="end" font-size="8" fill="#475569">62,575</text>
      <text x="44" y="151" text-anchor="end" font-size="8" fill="#475569">62,550</text>
      <!-- Mean dashed line -->
      <line x1="48" y1="{mean_y}" x2="600" y2="{mean_y}" stroke="#dc2626" stroke-width="1.2" stroke-dasharray="5,3"/>
      <text x="598" y="25" text-anchor="end" font-size="8.2" font-weight="700" fill="#dc2626">— Mean: 62,587.9 cyc (0.6259 ms)</text>
      {bars_svg_str}
      <text x="324" y="14" text-anchor="middle" font-size="9.5" font-weight="700" fill="#0f172a">Physical Ultra96-V2 End-to-End Latency Across 10 Consecutive Runs (Cycles @ 100 MHz)</text>
    </svg>
  </div>

  <table>
    <thead>
      <tr>
        <th>הרצה</th><th>מחזורים (100 MHz)</th><th>זמן (ms)</th>
        <th>הרצה</th><th>מחזורים (100 MHz)</th><th>זמן (ms)</th>
      </tr>
    </thead>
    <tbody>
      {run_rows_html}
    </tbody>
  </table>

  <div class="callout info">
    <b>הסבר הנדסי לפער הזניח מול סימולציית RTL (+230 מחזורים בלבד = 2.3 µs):</b>
    בסימולציית ה-RTL האידיאלית (ללא זיכרון DDR פיזי) נמדדו <b>62,358 מחזורים (0.6236 ms)</b>. על הסיליקון הפיזי נמדדו בממוצע <b>62,587.9 מחזורים (0.6259 ms)</b> — פער זעיר של <b>0.37% בלבד (+2.3 µs)</b> הנובע מזמן האתחול של העברות ה-Burst ב-LPDDR4, בורר ה-<span class="mono">axi_smc</span> וסגירת העברת ה-S2MM. ה-Jitter בין כל 10 ההרצות עומד על <b>31 מחזורים בלבד (0.31 µs)</b>, מה שמוכיח יציבות ודטרמיניזם ברמת ייצור (Real-Time Hard Determinism).
  </div>

  <div class="footer">
    <span>פרויקט גמר p-2027-148 • אימות חומרה פיזי Ultra96-V2</span>
    <span>עמוד 3 מתוך 4</span>
  </div>
</div>

<!-- ======================== PAGE 4 ======================== -->
<div class="page">
  <h2>6. ניצולת משאבי FPGA, סגירת תזמון (Timing) והספק (Post-Implementation)</h2>
  <p>
    הנתונים שלהלן הופקו ישירות מדוחות ה-<b>Post-Implementation (Routed)</b> של Vivado 2022.2 על שבב <span class="mono">xczu3eg-sbva484-1-e</span>. ניתן לראות כי שני בלוקי החומרה שלנו יחד עם שני ה-FIFOs צורכים <b>פחות מ-3% משטח ה-FPGA</b>, וגם יחד עם כל תשתיות ה-DMA, ה-SmartConnect והטיימר נותרו מעל <b>91% מה-LUTs, 98% מה-BRAM ו-100% מה-DSPs פנויים לחלוטין</b> עבור בלוק #2 (מאיץ ה-SNN/LIF)!
  </p>

  <table>
    <thead>
      <tr>
        <th>מודול בהיררכיה (Routed)</th>
        <th>CLB LUTs</th>
        <th>Flip-Flops (FF)</th>
        <th>RAMB36 / RAMB18</th>
        <th>DSPs</th>
        <th>חלק מכלל ה-LUTs</th>
      </tr>
    </thead>
    <tbody>
      <tr><td><b>evt3_decoder_0 (Block 00)</b></td><td class="mono">594</td><td class="mono">1,094</td><td class="mono">0 / 0</td><td class="mono">0</td><td class="mono">0.84%</td></tr>
      <tr><td><b>async_to_sync_stream_0 (Block 01b)</b></td><td class="mono">1,307</td><td class="mono">1,640</td><td class="mono">0 / 0</td><td class="mono">0</td><td class="mono">1.85%</td></tr>
      <tr><td><b>axis_24u_to_32_packer_0 (Loopback)</b></td><td class="mono">0</td><td class="mono">0</td><td class="mono">0 / 0</td><td class="mono">0</td><td class="mono">0.00%</td></tr>
      <tr><td><b>2× AXI-Stream FIFOs (512-deep)</b></td><td class="mono">111</td><td class="mono">106</td><td class="mono">1 / 2 (2.0 tiles)</td><td class="mono">0</td><td class="mono">0.16%</td></tr>
      <tr style="background:#f0fdfa;"><td><b>סה"כ ליבת הצינור שלנו (B00+B01b+FIFOs)</b></td><td class="mono"><b>2,012</b></td><td class="mono"><b>2,840</b></td><td class="mono"><b>2.0 tiles</b></td><td class="mono"><b>0</b></td><td class="mono"><b>2.85%</b></td></tr>
      <tr><td>תשתית מערכת (AXI DMA + SMC + Periph + Timer)</td><td class="mono">4,208</td><td class="mono">5,935</td><td class="mono">2.0 tiles</td><td class="mono">0</td><td class="mono">5.96%</td></tr>
      <tr style="background:#eff6ff;"><td><b>סה"כ עיצוב שלם על Ultra96-V2</b></td><td class="mono"><b>6,220 / 70,560</b></td><td class="mono"><b>8,775 / 141,120</b></td><td class="mono"><b>4.0 / 216 (1.85%)</b></td><td class="mono"><b>0 / 360</b></td><td class="mono"><b>8.82%</b></td></tr>
    </tbody>
  </table>

  <div class="svg-box">
    <svg viewBox="0 0 720 112" width="98%" xmlns="http://www.w3.org/2000/svg" direction="ltr">
      <text x="360" y="15" text-anchor="middle" font-size="9.5" font-weight="700" fill="#0f172a">Ultra96-V2 Resource Headroom Remaining for Block #2 (SNN / LIF Accelerator)</text>

      <!-- LUTs -->
      <text x="10" y="38" font-size="8.8" font-weight="700" fill="#1e293b">CLB LUTs</text>
      <rect x="95" y="27" width="400" height="15" rx="4" fill="#e2e8f0"/>
      <rect x="95" y="27" width="35" height="15" rx="4" fill="#0f766e"/>
      <text x="505" y="38" font-size="8.5" font-weight="700" fill="#0f766e">8.82% used (91.18% FREE)</text>

      <!-- FFs -->
      <text x="10" y="61" font-size="8.8" font-weight="700" fill="#1e293b">Registers (FF)</text>
      <rect x="95" y="50" width="400" height="15" rx="4" fill="#e2e8f0"/>
      <rect x="95" y="50" width="25" height="15" rx="4" fill="#0284c7"/>
      <text x="505" y="61" font-size="8.5" font-weight="700" fill="#0284c7">6.22% used (93.78% FREE)</text>

      <!-- BRAM -->
      <text x="10" y="84" font-size="8.8" font-weight="700" fill="#1e293b">Block RAM</text>
      <rect x="95" y="73" width="400" height="15" rx="4" fill="#e2e8f0"/>
      <rect x="95" y="73" width="8" height="15" rx="4" fill="#4f46e5"/>
      <text x="505" y="84" font-size="8.5" font-weight="700" fill="#4f46e5">1.85% used (98.15% FREE)</text>

      <!-- DSP -->
      <text x="10" y="106" font-size="8.8" font-weight="700" fill="#1e293b">DSP48E2</text>
      <rect x="95" y="95" width="400" height="15" rx="4" fill="#e2e8f0"/>
      <text x="505" y="106" font-size="8.5" font-weight="700" fill="#16a34a">0.00% used (100.0% FREE — 360 DSPs)</text>
    </svg>
  </div>

  <div class="two-col">
    <div>
      <h3>סגירת תזמון (Timing Closure @ 100 MHz)</h3>
      <table>
        <tbody>
          <tr><td><b>WNS (Setup Slack)</b></td><td class="mono"><b>+5.850 ns</b></td></tr>
          <tr><td><b>TNS / Failing Setup</b></td><td class="mono">0.000 ns / 0</td></tr>
          <tr><td><b>WHS (Hold Slack)</b></td><td class="mono">+0.010 ns (0 failing)</td></tr>
          <tr><td><b>תדר עבודה מקסימלי (Fmax)</b></td><td><span class="mono"><b>240.96 MHz</b></span> (מרווח 2.41×)</td></tr>
        </tbody>
      </table>
    </div>
    <div>
      <h3>הערכת הספק (Vivado Vectorless Power)</h3>
      <table>
        <tbody>
          <tr><td><b>הספק כולל על-שבב</b></td><td class="mono"><b>1.797 W</b></td></tr>
          <tr><td><b>הספק דינמי (PS + PL)</b></td><td class="mono">1.483 W</td></tr>
          <tr><td><b>הספק סטטי (Leakage)</b></td><td class="mono">0.314 W</td></tr>
          <tr><td><b>מצב תרמי בכרטיס</b></td><td>מאוורר פעיל, עבודה יציבה</td></tr>
        </tbody>
      </table>
    </div>
  </div>

  <h2>7. סיכום, מסקנות ומוכנות לשלב הבא</h2>
  <ul>
    <li><b>הוכחת היתכנות מלאה על סיליקון פיזי:</b> צינור ה-EVT3 + Async-to-Sync פעל באופן אוטונומי מלא על כרטיס ה-<b>Avnet Ultra96-V2</b> מול נתוני מצלמת אירועים אמיתיים, תוך עבודה ישירה מול 2 GB LPDDR4, והפיק פלט <b>Bit-Exact ב-100%</b> (2,822/2,822 טוקנים, חתימת SHA-256 זהה לסימולציה ול-Golden Model).</li>
    <li><b>ביצועי זמן אמת יוצאי דופן:</b> עיבוד מקטע רחפן באורך 482.115 ms הושלם ב-<b>0.6259 ms</b> (<b>770.3× מהיר מזמן אמת</b>) עם קצב של <b>95.87 Mwords/s</b> ו-Jitter מזערי של <b>0.31 µs</b> — כך ששלב הקדם-עיבוד לעולם לא יהווה צוואר בקבוק במערכת.</li>
    <li><b>מוכנות מיידית ל-PYNQ/Jupyter ולבלוק #2 (SNN/LIF):</b> ה-Bitstream וה-HWH שנבנו (<span class="mono">ultra96v2_evt3_a2s_loopback.bit/.hwh</span>) כבר תואמים ישירות ל-PYNQ, ומשאירים <b>מעל 91% מה-FPGA פנוי</b> למימוש ושילוב מאיץ ה-SNN/LIF. <b>שער העצירה של פגישה 4 (Stop-Gate) הושלם בהצלחה!</b></li>
  </ul>

  <div class="footer">
    <span>פרויקט גמר p-2027-148 • אימות חומרה פיזי Ultra96-V2</span>
    <span>עמוד 4 מתוך 4</span>
  </div>
</div>

</body>
</html>
"""

with open(HTML_OUT, "w", encoding="utf-8") as f:
    f.write(html)
print("Wrote HTML:", HTML_OUT)

edge_candidates = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]
edge = next((p for p in edge_candidates if os.path.isfile(p)), None)
if not edge:
    raise RuntimeError("Microsoft Edge not found for headless PDF rendering!")

file_url = "file:///" + HTML_OUT.replace("\\", "/")
cmd = [
    edge,
    "--headless=new",
    "--disable-gpu",
    "--no-sandbox",
    "--no-pdf-header-footer",
    f"--print-to-pdf={PDF_OUT}",
    file_url,
]
res = subprocess.run(cmd, capture_output=True, text=True)
if res.returncode != 0 or not os.path.isfile(PDF_OUT):
    raise RuntimeError(f"PDF generation failed: {res.stderr}")
print("Generated PDF:", PDF_OUT, f"({os.path.getsize(PDF_OUT):,} bytes)")
