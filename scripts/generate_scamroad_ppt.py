"""
Generates an attractive, professional 16:9 widescreen presentation (.pptx)
explaining the ScamRoad website and project in simple language for classroom presentation.
"""
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pathlib import Path
import shutil

def create_presentation():
    prs = Presentation()
    # 16:9 widescreen layout (13.33 x 7.5 inches)
    prs.slide_width = Inches(13.33)
    prs.slide_height = Inches(7.5)

    # Color Palette
    COLOR_BG = RGBColor(15, 23, 42)          # Deep Slate #0F172A
    COLOR_CARD = RGBColor(30, 41, 59)        # Card Slate #1E293B
    COLOR_AMBER = RGBColor(245, 158, 11)     # Accent Amber #F59E0B
    COLOR_CYAN = RGBColor(56, 189, 248)      # Tech Cyan #38BDF8
    COLOR_WHITE = RGBColor(255, 255, 255)    # White
    COLOR_MUTED = RGBColor(148, 163, 184)    # Slate 400
    COLOR_DARK_TEXT = RGBColor(15, 23, 42)

    blank_layout = prs.slide_layouts[6]

    def add_slide_background(slide, color=COLOR_BG):
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
        bg.fill.solid()
        bg.fill.fore_color.rgb = color
        bg.line.fill.background()
        return bg

    def add_header(slide, title, category="SCAMROAD AI · CLASS PRESENTATION"):
        # Category pill
        cat_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(11.7), Inches(0.4))
        tf_cat = cat_box.text_frame
        tf_cat.word_wrap = True
        p_cat = tf_cat.paragraphs[0]
        p_cat.text = category.upper()
        p_cat.font.size = Pt(11)
        p_cat.font.bold = True
        p_cat.font.color.rgb = COLOR_AMBER

        # Main Title
        title_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.7), Inches(11.7), Inches(0.8))
        tf = title_box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(28)
        p.font.bold = True
        p.font.color.rgb = COLOR_WHITE

        # Divider line
        line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(1.5), Inches(11.7), Inches(0.02))
        line.fill.solid()
        line.fill.fore_color.rgb = COLOR_CARD
        line.line.fill.background()

    # ==========================================
    # SLIDE 1: Title Slide
    # ==========================================
    slide1 = prs.slides.add_slide(blank_layout)
    add_slide_background(slide1)

    # Accent decorative bar
    bar = slide1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(1.8), Inches(0.15), Inches(3.8))
    bar.fill.solid()
    bar.fill.fore_color.rgb = COLOR_AMBER
    bar.line.fill.background()

    # Title Box
    tbox = slide1.shapes.add_textbox(Inches(1.2), Inches(1.6), Inches(11.0), Inches(3.2))
    tf1 = tbox.text_frame
    tf1.word_wrap = True

    p0 = tf1.paragraphs[0]
    p0.text = "COMPUTER VISION & CIVIL INFRASTRUCTURE PROJECT"
    p0.font.size = Pt(12)
    p0.font.bold = True
    p0.font.color.rgb = COLOR_AMBER
    p0.space_after = Pt(12)

    p1 = tf1.add_paragraph()
    p1.text = "ScamRoad — AI Road Distress\nInspection & Audit Engine"
    p1.font.size = Pt(36)
    p1.font.bold = True
    p1.font.color.rgb = COLOR_WHITE
    p1.space_after = Pt(14)

    p2 = tf1.add_paragraph()
    p2.text = "Automated road defect detection using YOLO11, Drivable Surface Segmentation, and Municipal Triage."
    p2.font.size = Pt(16)
    p2.font.color.rgb = COLOR_MUTED

    # Bottom Info Card
    info_card = slide1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(5.8), Inches(11.7), Inches(1.0))
    info_card.fill.solid()
    info_card.fill.fore_color.rgb = COLOR_CARD
    info_card.line.fill.background()

    itf = info_card.text_frame
    itf.vertical_anchor = MSO_ANCHOR.MIDDLE
    ip = itf.paragraphs[0]
    ip.alignment = PP_ALIGN.LEFT
    ip.text = "   Role: AI Developer & Full-Stack Engineer   |   Tech: YOLO11, FastAPI, React, PyTorch   |   Focus: Indian Road Conditions"
    ip.font.size = Pt(13)
    ip.font.color.rgb = COLOR_CYAN

    # ==========================================
    # SLIDE 2: The Real-World Problem
    # ==========================================
    slide2 = prs.slides.add_slide(blank_layout)
    add_slide_background(slide2)
    add_header(slide2, "The Real Problem: The Road Quality Crisis")

    # 3 Cards for Problems
    problems = [
        ("Dangerous Potholes", "Thousands of road accidents occur annually in India due to unmonitored potholes, craters, and structural cracks.", COLOR_AMBER),
        ("Slow Manual Audits", "Municipal PWD engineers still inspect thousands of kilometers manually by foot or bike with clipboards and paper logs.", COLOR_CYAN),
        ("False Alarms in AI", "Standard AI models mistake road shadows, tree branches, lane markings, and roadside dirt for potholes.", COLOR_WHITE),
    ]
    card_w = Inches(3.64)
    card_h = Inches(4.5)
    for i, (title, desc, accent) in enumerate(problems):
        cx = Inches(0.8 + i * 4.03)
        c_shape = slide2.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, cx, Inches(2.0), card_w, card_h)
        c_shape.fill.solid()
        c_shape.fill.fore_color.rgb = COLOR_CARD
        c_shape.line.fill.background()

        ctf = c_shape.text_frame
        ctf.word_wrap = True
        ctf.margin_left = Inches(0.3)
        ctf.margin_right = Inches(0.3)
        ctf.margin_top = Inches(0.4)

        cp0 = ctf.paragraphs[0]
        cp0.text = f"0{i+1}"
        cp0.font.size = Pt(18)
        cp0.font.bold = True
        cp0.font.color.rgb = accent
        cp0.space_after = Pt(14)

        cp1 = ctf.add_paragraph()
        cp1.text = title
        cp1.font.size = Pt(20)
        cp1.font.bold = True
        cp1.font.color.rgb = COLOR_WHITE
        cp1.space_after = Pt(12)

        cp2 = ctf.add_paragraph()
        cp2.text = desc
        cp2.font.size = Pt(14)
        cp2.font.color.rgb = COLOR_MUTED

    # ==========================================
    # SLIDE 3: The Solution - One Job Done Well
    # ==========================================
    slide3 = prs.slides.add_slide(blank_layout)
    add_slide_background(slide3)
    add_header(slide3, "Our Solution: 'One Job Done Well'")

    sol_box = slide3.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.9), Inches(11.7), Inches(1.4))
    sol_box.fill.solid()
    sol_box.fill.fore_color.rgb = COLOR_CARD
    sol_box.line.color.rgb = COLOR_AMBER
    stf = sol_box.text_frame
    stf.margin_left = Inches(0.4)
    stf.margin_top = Inches(0.3)
    sp = stf.paragraphs[0]
    sp.text = "ScamRoad Mission Statement:"
    sp.font.size = Pt(12)
    sp.font.bold = True
    sp.font.color.rgb = COLOR_AMBER
    sp2 = stf.add_paragraph()
    sp2.text = "Look at any road photo or dashcam video and report, accurately and completely, which defects are on the road surface — with an honest 'Not Sure' when uncertain."
    sp2.font.size = Pt(18)
    sp2.font.bold = True
    sp2.font.color.rgb = COLOR_WHITE

    # Key pillars
    pillars = [
        ("1. Real Road Surface Only", "Filters out off-road sidewalks, vehicles, trees, and buildings using drivable segmentation."),
        ("2. Honest Confidence Triage", "If confidence is 25%–65%, it flags 'Unsure' and queues it for human engineer review."),
        ("3. End-to-End PWD Records", "Directly outputs Pavement Condition Index (PCI) and automated Work Orders for road repair."),
    ]
    for i, (title, text) in enumerate(pillars):
        p_card = slide3.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8 + i * 4.03), Inches(3.6), Inches(3.64), Inches(3.0))
        p_card.fill.solid()
        p_card.fill.fore_color.rgb = COLOR_CARD
        p_card.line.fill.background()
        ptf = p_card.text_frame
        ptf.margin_left = Inches(0.3)
        ptf.margin_top = Inches(0.3)
        p0 = ptf.paragraphs[0]
        p0.text = title
        p0.font.size = Pt(17)
        p0.font.bold = True
        p0.font.color.rgb = COLOR_CYAN
        p0.space_after = Pt(10)
        p1 = ptf.add_paragraph()
        p1.text = text
        p1.font.size = Pt(13)
        p1.font.color.rgb = COLOR_MUTED

    # ==========================================
    # SLIDE 4: The 7-Stage Pipeline
    # ==========================================
    slide4 = prs.slides.add_slide(blank_layout)
    add_slide_background(slide4)
    add_header(slide4, "How It Works: 7-Stage Computer Vision Pipeline")

    stages = [
        ("Stage 1", "Input Gate", "MobileNetV3 checks if image actually contains a road. Rejects indoor/non-road images instantly."),
        ("Stage 2", "Drivable Mask", "Segmentates asphalt road surface. Ignores footpaths, trees, roadside shops, and sky."),
        ("Stage 3", "YOLO11 Detector", "Ultralytics YOLO11 model detects potholes and alligator cracks with bounding boxes."),
        ("Stage 4", "Weighted Box Fusion", "Merges overlapping detections and stabilizes box coordinates."),
        ("Stage 5", "Puddle Filter", "Separates harmless water reflections from real structural craters."),
        ("Stage 6", "ByteTrack Video", "Tracks defects frame-by-frame across dashcam video without double-counting."),
        ("Stage 7", "Human Triage", "Sends borderline detections (25-65%) to human inspection queue."),
    ]
    sw = Inches(1.58)
    sh = Inches(4.8)
    for i, (stage, name, details) in enumerate(stages):
        sx = Inches(0.8 + i * 1.7)
        s_box = slide4.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, sx, Inches(1.9), sw, sh)
        s_box.fill.solid()
        s_box.fill.fore_color.rgb = COLOR_CARD
        s_box.line.color.rgb = COLOR_AMBER if i in [2, 6] else COLOR_CARD
        stf = s_box.text_frame
        stf.margin_left = Inches(0.12)
        stf.margin_right = Inches(0.12)
        stf.margin_top = Inches(0.2)
        p_st = stf.paragraphs[0]
        p_st.text = stage
        p_st.font.size = Pt(11)
        p_st.font.bold = True
        p_st.font.color.rgb = COLOR_AMBER
        p_name = stf.add_paragraph()
        p_name.text = name
        p_name.font.size = Pt(14)
        p_name.font.bold = True
        p_name.font.color.rgb = COLOR_WHITE
        p_name.space_after = Pt(8)
        p_det = stf.add_paragraph()
        p_det.text = details
        p_det.font.size = Pt(11)
        p_det.font.color.rgb = COLOR_MUTED

    # ==========================================
    # SLIDE 5: Website Features Overview
    # ==========================================
    slide5 = prs.slides.add_slide(blank_layout)
    add_slide_background(slide5)
    add_header(slide5, "Website Features: What Each Page Does")

    pages_info = [
        ("Home (/) Overview", "Telemetry corridor view, real-world pilot metrics, and Indian road survey comparison."),
        ("Detect (/detect)", "Upload image or dashcam video. Adjust confidence (Balanced/High Precision/High Recall)."),
        ("Records (/records)", "Chainage logs, Pavement Condition Index (PCI 0-100), and PDF/CSV/GeoJSON export."),
        ("Review (/review)", "Human-in-the-loop triage queue: engineers verify or reject borderline defect reports."),
        ("Benchmarks (/benchmarks)", "Empirical scorecards on test datasets (TEST-A, TEST-B, TEST-C) with zero fake numbers."),
        ("Method (/method)", "Full technical methodology, IRC:82 standards reference, and student research disclaimers."),
    ]
    for i, (title, desc) in enumerate(pages_info):
        row = i // 3
        col = i % 3
        px = Inches(0.8 + col * 4.03)
        py = Inches(2.0 + row * 2.45)
        p_card = slide5.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, px, py, Inches(3.64), Inches(2.1))
        p_card.fill.solid()
        p_card.fill.fore_color.rgb = COLOR_CARD
        p_card.line.fill.background()
        ptf = p_card.text_frame
        ptf.margin_left = Inches(0.25)
        ptf.margin_top = Inches(0.25)
        p0 = ptf.paragraphs[0]
        p0.text = title
        p0.font.size = Pt(16)
        p0.font.bold = True
        p0.font.color.rgb = COLOR_CYAN
        p0.space_after = Pt(6)
        p1 = ptf.add_paragraph()
        p1.text = desc
        p1.font.size = Pt(13)
        p1.font.color.rgb = COLOR_MUTED

    # ==========================================
    # SLIDE 6: Solving False Positives (Key Tech)
    # ==========================================
    slide6 = prs.slides.add_slide(blank_layout)
    add_slide_background(slide6)
    add_header(slide6, "Key Innovation: Eliminating False Alarms")

    card_left = slide6.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(2.0), Inches(5.6), Inches(4.7))
    card_left.fill.solid()
    card_left.fill.fore_color.rgb = COLOR_CARD
    card_left.line.fill.background()
    ltf = card_left.text_frame
    ltf.margin_left = Inches(0.4)
    ltf.margin_top = Inches(0.4)
    lp0 = ltf.paragraphs[0]
    lp0.text = "Traditional YOLO Defect: Hallucinations"
    lp0.font.size = Pt(18)
    lp0.font.bold = True
    lp0.font.color.rgb = RGBColor(239, 68, 68)
    lp0.space_after = Pt(12)
    bullets_left = [
        "Mistakes tree shadows on asphalt for dark potholes.",
        "Detects roadside rubbish, drain grates, and manholes.",
        "Labels sidewalk curb damage as road driving surface defects.",
        "Double-counts same pothole in successive video frames.",
    ]
    for b in bullets_left:
        bp = ltf.add_paragraph()
        bp.text = f"• {b}"
        bp.font.size = Pt(13)
        bp.font.color.rgb = COLOR_MUTED
        bp.space_after = Pt(6)

    card_right = slide6.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.9), Inches(2.0), Inches(5.6), Inches(4.7))
    card_right.fill.solid()
    card_right.fill.fore_color.rgb = COLOR_CARD
    card_right.line.fill.background()
    rtf = card_right.text_frame
    rtf.margin_left = Inches(0.4)
    rtf.margin_top = Inches(0.4)
    rp0 = rtf.paragraphs[0]
    rp0.text = "ScamRoad Solution: Defense in Depth"
    rp0.font.size = Pt(18)
    rp0.font.bold = True
    rp0.font.color.rgb = COLOR_CYAN
    rp0.space_after = Pt(12)
    bullets_right = [
        "Drivable Surface Mask rejects anything outside the asphalt boundary.",
        "Input Gate rejects non-road photos (office, indoor, non-pavement).",
        "Puddle Classifier discriminates water surface from physical depressions.",
        "ByteTrack assigns consistent IDs across dashcam video frames.",
        "Human Review Queue flags borderline (25-65%) confidence cases.",
    ]
    for b in bullets_right:
        bp = rtf.add_paragraph()
        bp.text = f"✔ {b}"
        bp.font.size = Pt(13)
        bp.font.color.rgb = COLOR_WHITE
        bp.space_after = Pt(6)

    # ==========================================
    # SLIDE 7: Empirical Results
    # ==========================================
    slide7 = prs.slides.add_slide(blank_layout)
    add_slide_background(slide7)
    add_header(slide7, "Empirical Results: Real Data Testing")

    kpis = [
        ("TEST-A Clean Specificity", "98.81%", "Proves system does not report false potholes on clean, undamaged roads."),
        ("TEST-B Clutter False Alarms", "1.33%", "Low false alarms when exposed to vehicles, pedestrians, signs, and shadows."),
        ("TEST-C Non-Road Rejection", "95.00%", "Accurately rejects living rooms, food, pets, and non-road photos."),
        ("Video False Alarm Rate", "0.00 / min", "Zero false positives per minute on continuous highway dashcam footage."),
    ]
    for i, (name, val, detail) in enumerate(kpis):
        kx = Inches(0.8 + (i % 2) * 6.0)
        ky = Inches(2.0 + (i // 2) * 2.5)
        k_card = slide7.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, kx, ky, Inches(5.6), Inches(2.1))
        k_card.fill.solid()
        k_card.fill.fore_color.rgb = COLOR_CARD
        k_card.line.fill.background()
        ktf = k_card.text_frame
        ktf.margin_left = Inches(0.3)
        ktf.margin_top = Inches(0.2)
        kp0 = ktf.paragraphs[0]
        kp0.text = name
        kp0.font.size = Pt(14)
        kp0.font.color.rgb = COLOR_MUTED
        kp1 = ktf.add_paragraph()
        kp1.text = val
        kp1.font.size = Pt(36)
        kp1.font.bold = True
        kp1.font.color.rgb = COLOR_AMBER
        kp2 = ktf.add_paragraph()
        kp2.text = detail
        kp2.font.size = Pt(11)
        kp2.font.color.rgb = COLOR_CYAN

    # ==========================================
    # SLIDE 8: Tech Stack
    # ==========================================
    slide8 = prs.slides.add_slide(blank_layout)
    add_slide_background(slide8)
    add_header(slide8, "System Architecture & Technology Stack")

    stack_cards = [
        ("AI / ML Core", ["Python 3.12 & PyTorch", "Ultralytics YOLO11", "MobileNetV3 Input Gate", "ByteTrack Tracker"]),
        ("Backend Server", ["FastAPI Framework", "Uvicorn ASGI Server", "OpenCV Image Pipeline", "Pydantic Schemas"]),
        ("Frontend Web App", ["React 18 & TypeScript", "Tailwind CSS & Framer", "Vite Build Tooling", "Lucide Icons"]),
        ("Data & Standards", ["IRC:82-2015 Guidelines", "GeoJSON & Chainage", "Pavement Index (PCI)", "JSON / CSV Exporters"]),
    ]
    for i, (cat, items) in enumerate(stack_cards):
        cx = Inches(0.8 + i * 3.0)
        c_shape = slide8.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, cx, Inches(2.0), Inches(2.7), Inches(4.7))
        c_shape.fill.solid()
        c_shape.fill.fore_color.rgb = COLOR_CARD
        c_shape.line.fill.background()
        ctf = c_shape.text_frame
        ctf.margin_left = Inches(0.2)
        ctf.margin_top = Inches(0.3)
        cp0 = ctf.paragraphs[0]
        cp0.text = cat
        cp0.font.size = Pt(16)
        cp0.font.bold = True
        cp0.font.color.rgb = COLOR_AMBER
        cp0.space_after = Pt(14)
        for item in items:
            ip = ctf.add_paragraph()
            ip.text = f"• {item}"
            ip.font.size = Pt(13)
            ip.font.color.rgb = COLOR_WHITE
            ip.space_after = Pt(10)

    # ==========================================
    # SLIDE 9: Viva & Exam Questions (Sneak Peek)
    # ==========================================
    slide9 = prs.slides.add_slide(blank_layout)
    add_slide_background(slide9)
    add_header(slide9, "Viva Voce: Common Questions Asked by Examiners")

    questions = [
        ("Q: Why use YOLO11 instead of older models?", "A: YOLO11 offers higher mAP with lower parameter count, enabling real-time inference on edge cameras."),
        ("Q: How does the system handle rain and puddles?", "A: A dedicated puddle classifier analyzes surface reflectance and edge gradient to avoid false alarms."),
        ("Q: What if the road camera shakes?", "A: ByteTrack with Kalman filters tracks defect centroids across successive frames smoothly."),
        ("Q: Why is there a Human Review queue?", "A: In real-world engineering, 100% automated confidence is a myth. Low-confidence cases require expert sign-off."),
    ]
    for i, (q, a) in enumerate(questions):
        qx = Inches(0.8 + (i % 2) * 6.0)
        qy = Inches(2.0 + (i // 2) * 2.5)
        q_card = slide9.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, qx, qy, Inches(5.6), Inches(2.1))
        q_card.fill.solid()
        q_card.fill.fore_color.rgb = COLOR_CARD
        q_card.line.fill.background()
        qtf = q_card.text_frame
        qtf.margin_left = Inches(0.3)
        qtf.margin_top = Inches(0.2)
        qp0 = qtf.paragraphs[0]
        qp0.text = q
        qp0.font.size = Pt(13)
        qp0.font.bold = True
        qp0.font.color.rgb = COLOR_CYAN
        qp0.space_after = Pt(6)
        qp1 = qtf.add_paragraph()
        qp1.text = a
        qp1.font.size = Pt(12)
        qp1.font.color.rgb = COLOR_MUTED

    # ==========================================
    # SLIDE 10: Conclusion & Demo
    # ==========================================
    slide10 = prs.slides.add_slide(blank_layout)
    add_slide_background(slide10)

    cbox = slide10.shapes.add_textbox(Inches(1.5), Inches(1.8), Inches(10.3), Inches(4.0))
    ctf10 = cbox.text_frame
    ctf10.word_wrap = True

    cp0 = ctf10.paragraphs[0]
    cp0.alignment = PP_ALIGN.CENTER
    cp0.text = "PROJECT IMPACT & CONCLUSION"
    cp0.font.size = Pt(14)
    cp0.font.bold = True
    cp0.font.color.rgb = COLOR_AMBER
    cp0.space_after = Pt(14)

    cp1 = ctf10.add_paragraph()
    cp1.alignment = PP_ALIGN.CENTER
    cp1.text = "Transforming Road Maintenance with Honest AI"
    cp1.font.size = Pt(32)
    cp1.font.bold = True
    cp1.font.color.rgb = COLOR_WHITE
    cp1.space_after = Pt(16)

    cp2 = ctf10.add_paragraph()
    cp2.alignment = PP_ALIGN.CENTER
    cp2.text = "By replacing slow manual surveys with automated, road-only detection and an engineering review loop,\nScamRoad helps public works departments fix dangerous roads faster and save lives."
    cp2.font.size = Pt(16)
    cp2.font.color.rgb = COLOR_MUTED
    cp2.space_after = Pt(30)

    cp3 = ctf10.add_paragraph()
    cp3.alignment = PP_ALIGN.CENTER
    cp3.text = "Thank You!   ·   Live Demo Available on Localhost:3000   ·   Questions & Answers"
    cp3.font.size = Pt(18)
    cp3.font.bold = True
    cp3.font.color.rgb = COLOR_CYAN

    # Save presentation
    output_path = Path(r"C:\Users\PRIYE RANJAN\OneDrive\Desktop\COMPUTER VISION\scam_road\ScamRoad_Class_Presentation.pptx")
    prs.save(str(output_path))
    print(f"Presentation saved successfully to: {output_path}")

    # Also copy to artifact directory
    artifact_dir = Path(r"C:\Users\PRIYE RANJAN\.gemini\antigravity\brain\8f5a66d6-4840-4b54-85df-b739995e94a1")
    shutil.copy2(output_path, artifact_dir / "ScamRoad_Class_Presentation.pptx")
    print(f"Copied presentation to artifacts directory.")

if __name__ == "__main__":
    create_presentation()
