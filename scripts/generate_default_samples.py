"""
Generates clean, professional default pavement inspection images for ScamRoad web interface.
Replaces third-party news photos with technical synthetic pavement inspection graphics.
"""
from PIL import Image, ImageDraw, ImageFont
import math
import random
from pathlib import Path

random.seed(42)

def create_asphalt_texture(width=800, height=600, base_color=(52, 58, 64)):
    img = Image.new("RGB", (width, height), base_color)
    draw = ImageDraw.Draw(img)
    # Generate realistic tarmac aggregate speckles
    for _ in range(35000):
        x = random.randint(0, width - 1)
        y = random.randint(0, height - 1)
        val = random.randint(-25, 25)
        r = max(0, min(255, base_color[0] + val))
        g = max(0, min(255, base_color[1] + val))
        b = max(0, min(255, base_color[2] + val))
        draw.point((x, y), fill=(r, g, b))
    return img, draw

def add_hud_overlay(draw, width, height, title, chainage, tag="INSPECTION PASS"):
    # Grid lines
    for x in range(0, width, 100):
        draw.line([(x, 0), (x, height)], fill=(70, 80, 95), width=1)
    for y in range(0, height, 100):
        draw.line([(0, y), (width, y)], fill=(70, 80, 95), width=1)

    # Header bar
    draw.rectangle([(0, 0), (width, 40)], fill=(20, 24, 30))
    draw.text((15, 12), f"SCAMROAD AI · {title.upper()}", fill=(240, 240, 240))
    draw.text((width - 220, 12), f"CHAINAGE: {chainage}", fill=(200, 210, 225))

    # Corner brackets (HUD viewfinder)
    bracket_len = 30
    draw.line([(20, 50), (20 + bracket_len, 50)], fill=(245, 158, 11), width=2)
    draw.line([(20, 50), (20, 50 + bracket_len)], fill=(245, 158, 11), width=2)

    draw.line([(width - 20, 50), (width - 20 - bracket_len, 50)], fill=(245, 158, 11), width=2)
    draw.line([(width - 20, 50), (width - 20, 50 + bracket_len)], fill=(245, 158, 11), width=2)

    draw.line([(20, height - 20), (20 + bracket_len, height - 20)], fill=(245, 158, 11), width=2)
    draw.line([(20, height - 20), (20, height - 20 - bracket_len)], fill=(245, 158, 11), width=2)

    draw.line([(width - 20, height - 20), (width - 20 - bracket_len, height - 20)], fill=(245, 158, 11), width=2)
    draw.line([(width - 20, height - 20), (width - 20, height - 20 - bracket_len)], fill=(245, 158, 11), width=2)

    # Footer status
    draw.rectangle([(0, height - 30), (width, height)], fill=(15, 18, 22))
    draw.text((15, height - 22), "DRIVABLE SURFACE MASK: 98.4% · SENSOR: CALIBRATED · SYSTEM: NORMAL", fill=(148, 163, 184))


def generate_bengaluru_overview():
    width, height = 800, 600
    img, draw = create_asphalt_texture(width, height, (45, 48, 54))
    
    # Draw perspective road lane markings
    lane_color = (235, 235, 235)
    draw.polygon([(360, 120), (440, 120), (520, height), (280, height)], fill=(40, 44, 50))
    # Dashed center line
    for y in range(140, height, 70):
        draw.polygon([(395, y), (405, y), (408, min(height, y + 40)), (392, min(height, y + 40))], fill=lane_color)

    # Left and right solid verge lines
    draw.line([(260, 120), (100, height)], fill=lane_color, width=4)
    draw.line([(540, 120), (700, height)], fill=lane_color, width=4)

    # Synthetic simulated distress zones (pothole targets with measurement circles)
    potholes = [(340, 360, 70, 45), (460, 420, 60, 38), (380, 490, 85, 50)]
    for x, y, w, h in potholes:
        draw.ellipse([x - w//2, y - h//2, x + w//2, y + h//2], fill=(24, 26, 30), outline=(15, 16, 18), width=3)
        draw.ellipse([x - w//4, y - h//4, x + w//4, y + h//4], fill=(12, 14, 16))

    add_hud_overlay(draw, width, height, "Standard Pavement Corridor Inspection", "ORR-KM 24.600")
    return img


def generate_pothole_nh44():
    width, height = 640, 480
    img, draw = create_asphalt_texture(width, height, (55, 60, 68))
    # Road edge stripe
    draw.line([(width - 80, 0), (width - 80, height)], fill=(240, 240, 240), width=8)

    # Single focal pothole crater with internal depth contour
    cx, cy = 300, 260
    draw.ellipse([cx - 130, cy - 85, cx + 130, cy + 85], fill=(28, 30, 34), outline=(18, 20, 24), width=4)
    draw.ellipse([cx - 90, cy - 55, cx + 90, cy + 55], fill=(18, 20, 22))
    draw.ellipse([cx - 50, cy - 30, cx + 50, cy + 30], fill=(10, 12, 14))

    # Metric scale markers
    draw.line([(cx - 130, cy + 105), (cx + 130, cy + 105)], fill=(245, 158, 11), width=2)
    draw.line([(cx - 130, cy + 100), (cx - 130, cy + 110)], fill=(245, 158, 11), width=2)
    draw.line([(cx + 130, cy + 100), (cx + 130, cy + 110)], fill=(245, 158, 11), width=2)
    draw.text((cx - 35, cy + 115), "DIA: 420mm", fill=(245, 158, 11))

    add_hud_overlay(draw, width, height, "NH-44 Corridor Pothole Target", "KM 14.320 / LANE 2")
    return img


def generate_asphalt_crater():
    width, height = 640, 480
    img, draw = create_asphalt_texture(width, height, (60, 65, 72))

    # Heavy aggregate breakout pattern
    cx, cy = 320, 240
    draw.ellipse([cx - 140, cy - 100, cx + 140, cy + 100], fill=(32, 35, 40), outline=(22, 24, 28), width=3)
    # Simulating loose gravel aggregate stones
    for _ in range(80):
        gx = cx + random.randint(-110, 110)
        gy = cy + random.randint(-75, 75)
        if math.hypot((gx - cx)/110, (gy - cy)/75) < 1.0:
            rad = random.randint(3, 9)
            stone_c = random.randint(140, 210)
            draw.ellipse([gx - rad, gy - rad, gx + rad, gy + rad], fill=(stone_c, stone_c, stone_c), outline=(70, 70, 70))

    add_hud_overlay(draw, width, height, "State Highway 17 Surface Crater", "KM 88.200 / WHEELPATH")
    return img


def generate_alligator_cracks():
    width, height = 640, 480
    img, draw = create_asphalt_texture(width, height, (65, 70, 78))

    # Voronoi / polygon network for fatigue alligator cracking
    centers = [(160 + (i%3)*150 + random.randint(-20, 20), 120 + (i//3)*120 + random.randint(-20, 20)) for i in range(9)]
    for pt in centers:
        # Radiate crack lines
        for _ in range(5):
            angle = random.uniform(0, 2 * math.pi)
            dist = random.uniform(40, 90)
            end_x = int(pt[0] + dist * math.cos(angle))
            end_y = int(pt[1] + dist * math.sin(angle))
            draw.line([pt, (end_x, end_y)], fill=(18, 20, 22), width=random.choice([2, 3, 4]))

    add_hud_overlay(draw, width, height, "Fatigue Alligator Cracking Array", "SURFACE DEFECT CLUSTER")
    return img


def generate_civil_distress_diagram():
    width, height = 640, 480
    img = Image.new("RGB", (width, height), (28, 32, 40))
    draw = ImageDraw.Draw(img)

    # Road cross-section schematic
    draw.rectangle([(80, 80), (560, 400)], fill=(44, 48, 56), outline=(90, 100, 115), width=2)
    # Lane divider
    for y in range(100, 390, 40):
        draw.line([(320, y), (320, y + 20)], fill=(200, 200, 200), width=4)

    # Longitudinal crack schematic
    draw.line([(200, 100), (205, 380)], fill=(239, 68, 68), width=3)
    draw.text((110, 220), "LONGITUDINAL\nCRACKING", fill=(239, 68, 68))

    # Transverse crack schematic
    draw.line([(340, 180), (540, 185)], fill=(59, 130, 246), width=3)
    draw.text((380, 150), "TRANSVERSE CRACKING", fill=(59, 130, 246))

    # Edge cracking schematic
    draw.line([(550, 260), (560, 370)], fill=(245, 158, 11), width=4)
    draw.text((450, 340), "EDGE CRACKING", fill=(245, 158, 11))

    add_hud_overlay(draw, width, height, "Pavement Distress Type Taxonomy", "IRC:82-2015 CLASSIFICATION")
    return img


def main():
    dest_dir = Path(r"C:\Users\PRIYE RANJAN\OneDrive\Desktop\COMPUTER VISION\scam_road\web\public\samples")
    dest_dir.mkdir(parents=True, exist_ok=True)

    print(f"Generating default sample images into: {dest_dir}")
    generate_bengaluru_overview().save(dest_dir / "bengaluru_potholes.jpg", quality=95)
    generate_pothole_nh44().save(dest_dir / "pothole_nh44.jpg", quality=95)
    generate_asphalt_crater().save(dest_dir / "asphalt_crater.jpg", quality=95)
    generate_alligator_cracks().save(dest_dir / "alligator_cracks.jpg", quality=95)
    generate_civil_distress_diagram().save(dest_dir / "civil_distress_diagram.jpg", quality=95)
    print("All 5 default road inspection images successfully updated.")

if __name__ == "__main__":
    main()
