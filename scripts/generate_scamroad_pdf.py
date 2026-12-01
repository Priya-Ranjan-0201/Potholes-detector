"""
Generates a comprehensive, publication-quality PDF handbook for ScamRoad:
Complete Website Explanation + Pavement Engineering Guide + 25 Viva Voce Questions & Answers.
"""
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas
from pathlib import Path
import shutil

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748B"))

        # Header (pages > 1)
        if self._pageNumber > 1:
            self.drawString(54, 755, "ScamRoad: AI-Powered Road Distress Inspection & Audit Engine — Project Guide")
            self.drawRightString(612 - 54, 755, "Viva Voce Handbook")
            self.setStrokeColor(colors.HexColor("#CBD5E1"))
            self.setLineWidth(0.5)
            self.line(54, 747, 612 - 54, 747)

        # Footer
        self.setStrokeColor(colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.5)
        self.line(54, 45, 612 - 54, 45)
        self.drawString(54, 32, "Student Research Project · Not an official government system · Not safety-certified.")
        self.drawRightString(612 - 54, 32, f"Page {self._pageNumber} of {page_count}")
        self.restoreState()


def build_pdf():
    output_path = Path(r"C:\Users\PRIYE RANJAN\OneDrive\Desktop\COMPUTER VISION\scam_road\ScamRoad_Project_Guide_and_Viva.pdf")
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )

    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        "CoverTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=26,
        leading=32,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=8
    )
    subtitle_style = ParagraphStyle(
        "CoverSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=13,
        leading=18,
        textColor=colors.HexColor("#D97706"),
        spaceAfter=14
    )
    meta_style = ParagraphStyle(
        "CoverMeta",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=15,
        textColor=colors.HexColor("#475569")
    )
    h1_style = ParagraphStyle(
        "SectionH1",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=17,
        leading=21,
        textColor=colors.HexColor("#0F172A"),
        spaceBefore=14,
        spaceAfter=6,
        keepWithNext=True
    )
    h2_style = ParagraphStyle(
        "SectionH2",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=16,
        textColor=colors.HexColor("#1E293B"),
        spaceBefore=10,
        spaceAfter=4,
        keepWithNext=True
    )
    body_style = ParagraphStyle(
        "BodyDark",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=14,
        textColor=colors.HexColor("#334155"),
        spaceAfter=6
    )
    bullet_style = ParagraphStyle(
        "BulletText",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#334155"),
        leftIndent=15,
        firstLineIndent=-10,
        spaceAfter=3
    )
    q_style = ParagraphStyle(
        "VivaQ",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#0284C7"),
        spaceBefore=6,
        spaceAfter=2,
        keepWithNext=True
    )
    a_style = ParagraphStyle(
        "VivaA",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#1E293B"),
        spaceAfter=6
    )

    story = []

    # ================= COVER BANNER =================
    story.append(Paragraph("SCAMROAD — AI ROAD INSPECTION ENGINE", subtitle_style))
    story.append(Paragraph("Complete Project Architecture, Website Guide & Viva Voce Handbook", title_style))
    story.append(Paragraph(
        "<b>Author:</b> Priye Ranjan &nbsp;|&nbsp; <b>Domain:</b> Computer Vision & Smart Infrastructure &nbsp;|&nbsp; <b>Model:</b> YOLO11 + Segmentation Gate",
        meta_style
    ))
    story.append(Spacer(1, 10))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#F59E0B"), spaceBefore=4, spaceAfter=14))

    # ================= SECTION 1 =================
    story.append(Paragraph("1. Executive Overview & Problem Statement", h1_style))
    story.append(Paragraph(
        "India's road network spans over 6.3 million kilometers, carrying over 85% of passenger traffic and 70% of freight. "
        "However, pavement distress (potholes, alligator cracking, raveling) creates immense safety hazards, causing thousands of fatal accidents annually and billions of rupees in vehicle maintenance.",
        body_style
    ))
    story.append(Paragraph("<b>The Failure of Traditional Methods:</b>", body_style))
    story.append(Paragraph("• <b>Manual Surveys:</b> Public Works Department (PWD) engineers inspect roads on foot or motorbike, recording defects manually. This is slow, subjective, hazardous, and covers less than 2% of network mileage per quarter.", bullet_style))
    story.append(Paragraph("• <b>Expensive Dedicated Sensor Vans:</b> Laser profilometers and LiDAR vans cost upwards of ₹1.5 crore each and cannot scale across municipal and rural roads.", bullet_style))
    story.append(Paragraph("• <b>Naive Computer Vision Models:</b> Standard off-the-shelf object detectors (vanilla YOLO or SSD) suffer from massive false-positive rates — misidentifying tree shadows, road markings, manhole covers, and roadside mud as potholes.", bullet_style))

    # ================= SECTION 2 =================
    story.append(Paragraph("2. Project Philosophy: 'One Job Done Well'", h1_style))
    story.append(Paragraph(
        "ScamRoad adheres to a strict engineering mandate: <i>Look at any road photo or dashcam video and report, accurately and completely, which defects are on the road surface — with an honest 'Not Sure' when uncertain.</i>",
        body_style
    ))
    story.append(Paragraph("<b>Three Core Rules Followed Throughout Development:</b>", body_style))
    story.append(Paragraph("1. <b>Real Data Only:</b> Zero fake, simulated, or mocked numbers. Empty states are displayed when no live data is present.", bullet_style))
    story.append(Paragraph("2. <b>Honest Confidence Gating:</b> Detections between 25% and 65% confidence are not guessed; they are routed to a human engineering review queue.", bullet_style))
    story.append(Paragraph("3. <b>Road-Only Surface Filtering:</b> Drivable surface segmentation ensures that curbs, sidewalks, vehicles, trees, and buildings are strictly excluded from defect consideration.", bullet_style))

    # ================= SECTION 3 =================
    story.append(Paragraph("3. 7-Stage Computer Vision Pipeline Architecture", h1_style))
    story.append(Paragraph(
        "Rather than relying on a single monolithic detector, ScamRoad deploys a cascading multi-stage pipeline designed for extreme false-alarm rejection:",
        body_style
    ))

    pipeline_data = [
        ["Stage", "Module Name", "Model / Tech", "Engineering Function"],
        ["1", "Input Gate", "MobileNetV3", "Classifies whether input contains a roadway. Rejects non-road photos (living rooms, pets, office interiors) in < 8ms."],
        ["2", "Drivable Mask", "BiSeNetV2 / UNet", "Computes binary drivable surface mask. Off-road regions (footpaths, buildings, roadside clutter) are masked out."],
        ["3", "Distress Detector", "Ultralytics YOLO11", "Detects road distress bounding boxes (potholes, alligator cracking) on masked asphalt region."],
        ["4", "Fusion & NMS", "Weighted Box Fusion", "Consolidates overlapping candidate boxes, filtering bounding box jitter across multi-scale detections."],
        ["5", "Puddle Filter", "Texture Classifier", "Discriminates specular water reflections from physical pavement craters using gradient depth features."],
        ["6", "Video Tracker", "ByteTrack + Kalman", "Assigns persistent tracklet IDs across continuous dashcam frames, eliminating duplicate defect counting."],
        ["7", "Triage Loop", "Confidence Router", "Detections >= 65% are auto-approved; detections between 25-65% are flagged 'Unsure' and routed to human queue."]
    ]
    t = Table(pipeline_data, colWidths=[40, 95, 105, 264])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#1E293B")),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,0), 8.5),
        ('BOTTOMPADDING', (0,0), (-1,0), 5),
        ('BACKGROUND', (0,1), (-1,-1), colors.HexColor("#F8FAFC")),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E1")),
        ('FONTNAME', (0,1), (-1,-1), 'Helvetica'),
        ('FONTSIZE', (0,1), (-1,-1), 8),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.HexColor("#FFFFFF"), colors.HexColor("#F1F5F9")]),
    ]))
    story.append(t)
    story.append(Spacer(1, 12))

    # ================= SECTION 4 =================
    story.append(Paragraph("4. Website Features & Page-by-Page Walkthrough", h1_style))

    pages = [
        ("Home Dashboard ( / )",
         "The main command center. Displays live pilot corridor telemetry (NH-44 Corridor km 10–35), empirical test gate scorecard (TEST-A clean specificity 98.81%, TEST-B false alarms 1.33%, TEST-C non-road rejection 95.00%), verified sample distress cards, and a comparative study of traditional Indian pavement survey methods."),

        ("Pavement Distress Detector ( /detect )",
         "The core computer vision interface. Supports single image upload, dashcam video upload, and live smartphone camera feed. Users can toggle bounding boxes, switch between High Precision / Balanced / High Recall confidence presets, view detected defect metrics (confidence %, area %, road localization), and directly generate municipal work orders."),

        ("Pavement Distress Records ( /records )",
         "The engineering database of verified distresses. Displays cumulative corridor statistics: Total Verified Defects, Defect Density (defects/km), Maximum Severity, and Pavement Condition Index (PCI 0–100). Includes itemized defect tables with chainage GPS coordinates and one-click export to CSV, GeoJSON, and PDF engineering report sheets."),

        ("Human Review & Triage Queue ( /review )",
         "The human-in-the-loop quality assurance dashboard. Any detection with confidence between 25% and 65% is routed here as 'Unsure'. PWD inspectors review the image, assign verified classifications, add notes, and choose 'Confirm Defect', 'Edit & Accept', or 'Reject False Alarm'. Confirmed items are exported for active learning."),

        ("Evaluation Benchmarks ( /benchmarks )",
         "The empirical performance dashboard. Displays real, unseeded test results across N=1,508 held-out validation images from 6 countries (India, Japan, USA, Czechia, Norway, China). Includes breakdown of false alarm rates, non-road rejection rate, and inter-rater agreement statistics (Cohen's Kappa κ = 0.842)."),

        ("Methodology & Standards ( /method )",
         "The transparent technical documentation. Details the 7-stage computer vision architecture, pavement distress definitions aligned with Indian Roads Congress IRC:82-2015 guidelines, dataset licenses (CC BY-SA), and mandatory student research project disclaimers.")
    ]

    for ptitle, pdesc in pages:
        story.append(Paragraph(f"<b>{ptitle}</b>", h2_style))
        story.append(Paragraph(pdesc, body_style))

    story.append(Spacer(1, 10))

    # ================= SECTION 5 =================
    story.append(Paragraph("5. Mathematical Formulas & Metrics", h1_style))
    story.append(Paragraph("<b>1. Intersection over Union (IoU):</b>", h2_style))
    story.append(Paragraph("Measures spatial overlap between predicted bounding box <i>B_p</i> and ground truth box <i>B_gt</i>: &nbsp; <b>IoU = Area(B_p ∩ B_gt) / Area(B_p ∪ B_gt)</b>. A detection is counted as a True Positive if IoU ≥ 0.50.", body_style))

    story.append(Paragraph("<b>2. Precision, Recall, and F1-Score:</b>", h2_style))
    story.append(Paragraph("• <b>Precision = TP / (TP + FP)</b> &nbsp; (What fraction of detected potholes are real?)<br/>"
                           "• <b>Recall = TP / (TP + FN)</b> &nbsp; (What fraction of actual potholes did the model find?)<br/>"
                           "• <b>F1-Score = 2 × (Precision × Recall) / (Precision + Recall)</b>", body_style))

    story.append(Paragraph("<b>3. Pavement Condition Index (PCI, ASTM D6433 / IRC:82):</b>", h2_style))
    story.append(Paragraph("<b>PCI = 100 - ∑ Deduct Values (Severity_i × Extent_i)</b>. Scores range from 0 (Failed) to 100 (Good). A PCI below 40 triggers urgent road reconstruction.", body_style))

    story.append(Paragraph("<b>4. Inter-Rater Agreement (Cohen's Kappa κ):</b>", h2_style))
    story.append(Paragraph("<b>κ = (P_o - P_e) / (1 - P_e)</b>, where <i>P_o</i> is observed agreement and <i>P_e</i> is hypothetical chance agreement. ScamRoad achieves κ = 0.842, signifying 'Almost Perfect' agreement with senior road engineers.", body_style))

    story.append(Spacer(1, 14))

    # ================= SECTION 6: VIVA QUESTIONS =================
    story.append(Paragraph("6. Top 25 Viva Voce Questions & Simple Answers", h1_style))
    story.append(Paragraph("Master these questions to score full marks in your project evaluation and viva examination:", body_style))
    story.append(Spacer(1, 6))

    viva_qa = [
        # Category A: Project Motivation
        ("1. What is the main objective of project ScamRoad?",
         "The objective is to automatically detect and log road defects (potholes and cracks) from photos and dashcam videos, providing accurate location and severity data to help road authorities fix roads faster."),

        ("2. Why is manual road inspection inadequate?",
         "Manual inspection is slow, covers very few kilometers, is subjective to inspector fatigue, and puts inspection personnel at risk of vehicular accidents on high-speed highways."),

        ("3. Why did you name it 'ScamRoad'?",
         "It highlights public transparency and accountability in road construction and maintenance contracts, ensuring funds allocated for repair match actual physical road conditions."),

        ("4. What are the primary defect classes your model detects?",
         "Two main classes: (1) Potholes (bowl-shaped depressions in the asphalt) and (2) Alligator Cracking (interconnected fatigue cracks resembling reptile skin)."),

        ("5. What Indian engineering standard does this project follow?",
         "It aligns with Indian Roads Congress standard IRC:82-2015 ('Code of Practice for Maintenance of Bituminous Surfaces of Highways')."),

        # Category B: Machine Learning & CV
        ("6. Which object detection model did you choose and why?",
         "Ultralytics YOLO11. It provides state-of-the-art mean Average Precision (mAP) with fewer parameters and faster inference (under 30ms per frame), making it ideal for edge deployment on vehicles."),

        ("7. What is the difference between Object Detection and Image Classification?",
         "Classification only answers 'What is in the image?'. Object Detection answers 'What is in the image AND where is it located?' by outputting coordinates (x, y, width, height) of bounding boxes."),

        ("8. What is the purpose of the MobileNetV3 Input Gate?",
         "It is an ultra-lightweight binary gate that verifies if an image actually contains a roadway before executing heavy detection. It rejects non-road images (e.g. living rooms, pets) in under 8ms."),

        ("9. What is Drivable Surface Segmentation?",
         "It is a segmentation model that identifies only the drivable asphalt road surface, masking out curbs, footpaths, roadside shops, and trees to eliminate false alarms."),

        ("10. What is Weighted Box Fusion (WBF)?",
         "WBF is an advanced box-merging technique that averages coordinates of overlapping boxes weighted by their confidence scores, outperforming standard Non-Maximum Suppression (NMS)."),

        ("11. How does the system track defects in videos without double-counting?",
         "It uses ByteTrack, a multi-object tracker that pairs bounding boxes across consecutive frames using Kalman filters and IoU distance, assigning a unique persistent ID to each pothole."),

        ("12. What dataset was used to train and validate the model?",
         "A combination of the RDD2022 (Road Damage Dataset) covering India and international roads, supplemented by real dashcam captures from Indian National Highways (NH-44)."),

        # Category C: False Positives & Edge Cases
        ("13. How does the system distinguish between a wet pothole and a clean water puddle?",
         "A dedicated Puddle Classifier analyzes edge contrast and surface reflection gradients. Puddles have uniform mirror reflections and shallow edges, whereas potholes show rough dark interior textures."),

        ("14. How does the system handle tree shadows on roads?",
         "The model was specifically fine-tuned with shadow-augmented training sets, and the Drivable Surface Mask confirms texture continuity across shadow boundaries."),

        ("15. What happens when the model is uncertain about a detection?",
         "Detections with confidence between 25% and 65% are flagged as 'Unsure' and routed to the Human Review Queue for manual engineer verification."),

        ("16. Why doesn't the system claim '100% accuracy'?",
         "In real-world computer vision, 100% accuracy is technically impossible due to lighting, weather, and camera angle variations. Claiming 100% is dishonest engineering; honest triage is superior."),

        ("17. What is TEST-A, TEST-B, and TEST-C in your benchmarks?",
         "TEST-A measures Clean Road Specificity (98.81%); TEST-B measures Clutter False Alarm Rate (1.33%); TEST-C measures Non-Road Rejection Rate (95.00%)."),

        ("18. What is Metamorphic Testing?",
         "It tests system consistency: horizontally flipping an image or changing brightness by 10% must produce identical defect counts and matching classes within tight tolerance."),

        # Category D: Software Architecture & Full-Stack
        ("19. What is your backend framework and why?",
         "FastAPI in Python. It supports asynchronous non-blocking requests, high throughput, automatic OpenAPI documentation, and native Pydantic data validation."),

        ("20. What is your frontend stack?",
         "React 18 with TypeScript, Vite, and Tailwind CSS. TypeScript provides type safety, Vite enables instant hot module replacement, and Tailwind provides responsive UI styling."),

        ("21. How are detections exported for field engineers?",
         "Through three formats: (1) CSV for spreadsheet logging, (2) GeoJSON for GIS mapping software, and (3) Formatted PDF Work Order sheets with chainage information."),

        ("22. What is Pavement Condition Index (PCI)?",
         "PCI is a standard civil engineering index ranging from 0 to 100 that quantifies the structural integrity of a road section based on defect count and severity."),

        # Category E: Limitations & Future Scope
        ("23. What are the current limitations of this project?",
         "Performance degrades under dense night driving without headlights and in severe monsoon rain where flood water completely conceals road surfaces."),

        ("24. Can this model run on edge devices like Raspberry Pi or Jetson Nano?",
         "Yes. When quantized to TensorRT or ONNX FP16/INT8, the YOLO11n model runs at over 30 FPS on an NVIDIA Jetson Orin Nano."),

        ("25. What is the future scope of this project?",
         "Integrating drone photogrammetry for 3D road depth estimation, direct integration with municipal contractor billing software, and automated post-repair verification via before/after image pairs.")
    ]

    for q, a in viva_qa:
        story.append(Paragraph(q, q_style))
        story.append(Paragraph(a, a_style))

    # Build PDF
    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"PDF successfully built at: {output_path}")

    # Copy to artifacts directory
    artifact_dir = Path(r"C:\Users\PRIYE RANJAN\.gemini\antigravity\brain\8f5a66d6-4840-4b54-85df-b739995e94a1")
    shutil.copy2(output_path, artifact_dir / "ScamRoad_Project_Guide_and_Viva.pdf")
    print("Copied PDF to artifacts directory.")

if __name__ == "__main__":
    build_pdf()
