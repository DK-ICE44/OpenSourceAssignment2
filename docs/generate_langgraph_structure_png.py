from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for name in [
        "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/calibri.ttf",
    ]:
        try:
            return ImageFont.truetype(name, size)
        except Exception:
            pass
    return ImageFont.load_default()


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    out_path = repo_root / "docs" / "langgraph_structure_updated.png"

    W, H = 1400, 900
    img = Image.new("RGB", (W, H), (12, 18, 32))
    d = ImageDraw.Draw(img)

    font_title = _load_font(36)
    font_node = _load_font(22)
    font_small = _load_font(18)

    def rounded_box(xy, radius=18, fill=(255, 255, 255), outline=(80, 100, 140), width=3):
        d.rounded_rectangle(list(xy), radius=radius, fill=fill, outline=outline, width=width)

    def arrow(p0, p1, color=(170, 200, 255), width=4, head=14):
        x0, y0 = p0
        x1, y1 = p1
        d.line([x0, y0, x1, y1], fill=color, width=width)
        # Arrow head
        import math

        ang = math.atan2(y1 - y0, x1 - x0)
        a1 = ang + math.pi * 0.85
        a2 = ang - math.pi * 0.85
        hx1 = x1 + head * math.cos(a1)
        hy1 = y1 + head * math.sin(a1)
        hx2 = x1 + head * math.cos(a2)
        hy2 = y1 + head * math.sin(a2)
        d.polygon([(x1, y1), (hx1, hy1), (hx2, hy2)], fill=color)

    def centered_text(box, text, font, fill=(20, 25, 45)):
        x0, y0, x1, y1 = box
        w = x1 - x0
        h = y1 - y0
        bb = d.textbbox((0, 0), text, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        d.text((x0 + (w - tw) / 2, y0 + (h - th) / 2), text, font=font, fill=fill)

    def label_text(pos, text, font, fill=(220, 230, 255)):
        d.text(pos, text, font=font, fill=fill)

    # Title
    title = "HR-IT Copilot — LangGraph Node Structure (updated)"
    bb = d.textbbox((0, 0), title, font=font_title)
    tw = bb[2] - bb[0]
    d.text(((W - tw) // 2, 30), title, font=font_title, fill=(240, 245, 255))

    # Node layout matches app/agents/graph.py
    nodes = {
        "START": (120, 140, 320, 220),
        "router": (420, 140, 680, 220),
        "hr_rag": (220, 380, 460, 470),
        "hr_leave": (510, 340, 780, 430),
        "it_support": (820, 380, 1090, 470),
        "admin_analytics": (570, 520, 900, 610),
        "general": (1010, 520, 1250, 610),
        "END": (1120, 140, 1300, 220),
    }

    fill_node = (245, 248, 255)
    fill_special = {
        "START": (210, 255, 234),
        "END": (255, 220, 220),
        "router": (255, 241, 200),
    }

    for name, box in nodes.items():
        fill = fill_special.get(name, fill_node)
        rounded_box(box, fill=fill)
        centered_text(box, name, font_node)

    def top_mid(name: str):
        x0, y0, x1, y1 = nodes[name]
        return ((x0 + x1) // 2, y0)

    def right_mid(name: str):
        x0, y0, x1, y1 = nodes[name]
        return (x1, (y0 + y1) // 2)

    # START -> router
    arrow((nodes["START"][2], (nodes["START"][1] + nodes["START"][3]) // 2), (nodes["router"][0], (nodes["router"][1] + nodes["router"][3]) // 2))

    # router -> conditional targets (via elbow)
    r_mid_bottom = ((nodes["router"][0] + nodes["router"][2]) // 2, nodes["router"][3])
    for target, via in [
        ("hr_rag", (320, 260)),
        ("hr_leave", (610, 260)),
        ("it_support", (970, 260)),
        ("admin_analytics", (760, 260)),
        ("general", (1130, 260)),
    ]:
        p0 = r_mid_bottom
        p1 = top_mid(target)
        d.line([p0, via, p1], fill=(170, 200, 255), width=4)
        arrow(via, p1, color=(170, 200, 255))

    # worker nodes -> END
    end_left = (nodes["END"][0], (nodes["END"][1] + nodes["END"][3]) // 2)
    for src in ["hr_rag", "hr_leave", "it_support", "admin_analytics", "general"]:
        p0 = right_mid(src)
        via = (end_left[0] - 30, p0[1])
        d.line([p0, via, end_left], fill=(255, 210, 140), width=4)
        arrow(via, end_left, color=(255, 210, 140))

    # Legend
    label_text((90, 250), "Edges:", font_node, fill=(240, 245, 255))
    label_text((90, 290), "START → router", font_small)
    label_text((90, 315), "router → { hr_rag | hr_leave | it_support | admin_analytics | general } (by _route)", font_small)
    label_text((90, 340), "{ worker } → END", font_small)

    label_text((90, 660), "Intent routing:", font_node, fill=(240, 245, 255))
    label_text((90, 700), "hr_policy → hr_rag", font_small)
    label_text((90, 725), "leave_* + pending_approvals → hr_leave", font_small)
    label_text((90, 750), "it_* → it_support", font_small)
    label_text((90, 775), "system_overview | audit_logs → admin_analytics", font_small)
    label_text((90, 800), "else → general", font_small)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    print(str(out_path))


if __name__ == "__main__":
    main()

