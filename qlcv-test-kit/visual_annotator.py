import io, subprocess, textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

def _get_font(size=24):
    for p in ["/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf"]:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def _capture_screen(driver):
    try:
        raw = driver.get_screenshot_as_png()
    except Exception:
        raw = subprocess.check_output(["adb", "exec-out", "screencap", "-p"])
    return Image.open(io.BytesIO(raw)).convert("RGB")

def _add_header_banner(img, title, detail, bg_color, border_color):
    w, h = img.size
    draw_img = ImageDraw.Draw(img)
    draw_img.rectangle([4, 4, w - 5, h - 5], outline=border_color, width=10)

    wrapped = textwrap.wrap(detail, width=max(34, w // 14))[:5]
    banner_h = 66 + len(wrapped) * 28
    canvas = Image.new("RGB", (w, h + banner_h), bg_color)
    canvas.paste(img, (0, banner_h))

    draw = ImageDraw.Draw(canvas)
    draw.text((24, 14), title, fill="#FFFFFF", font=_get_font(28))
    y = 52
    for line in wrapped:
        draw.text((24, y), line, fill="#FFFFFF", font=_get_font(21))
        y += 28
    return canvas

def render_annotated_result(driver, out_path, test_id, status, reason, suspect_loc=None, target_name=None):
    img = _capture_screen(driver)
    if status == "Pass":
        final_img = _add_header_banner(img, f"[PASS] {test_id} - ĐẠT YÊU CẦU", f"Kết quả: {reason}", "#1B5E20", "#00C853")
    elif status == "Blocked":
        final_img = _add_header_banner(img, f"[BLOCKED] {test_id} - BỊ CHẶN THỰC THI", f"Nguyên nhân: {reason}", "#E65100", "#FF8F00")
    else:
        final_img = _add_header_banner(img, f"[FAIL] {test_id} - PHÁT HIỆN LỖI", reason, "#B71C1C", "#D50000")
    final_img.save(out_path)
    return str(out_path)
