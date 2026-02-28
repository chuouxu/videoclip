import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from config import COVER_DIR
from models import Clip
from services.ffmpeg_service import extract_frame_at


def _find_bold_font() -> str:
    """Find a suitable bold system font for text rendering."""
    bold_font_candidates = [
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for font_path in bold_font_candidates:
        if os.path.exists(font_path):
            return font_path
    return ""


def _wrap_text(text: str, max_chars_per_line: int = 12) -> list[str]:
    """Wrap text into multiple lines."""
    lines = []
    current_line = ""
    for char in text:
        current_line += char
        if len(current_line) >= max_chars_per_line:
            lines.append(current_line)
            current_line = ""
    if current_line:
        lines.append(current_line)
    return lines


def _add_title_overlay(image_path: str, title: str, output_path: str) -> str:
    """Add title text overlay on the cover image with a #ffdf00 rounded rectangle background, centered."""
    image = Image.open(image_path)
    width, height = image.size

    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Use bold font, size proportional to image width
    # font_size = max(36, width // 14)
    font_size = max(60, width // 10)  # 从 36 改为 50
    font_path = _find_bold_font()

    if font_path:
        try:
            font = ImageFont.truetype(font_path, font_size)
        except (OSError, IOError):
            font = ImageFont.load_default()
    else:
        font = ImageFont.load_default()

    # Truncate title to 10 characters max
    display_title = title[:10] if len(title) > 10 else title

    # Measure text size
    bbox = draw.textbbox((0, 0), display_title, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]

    # Calculate rounded rectangle dimensions with padding
    horizontal_padding = 30
    vertical_padding = 16
    rect_width = text_width + horizontal_padding * 2
    rect_height = text_height + vertical_padding * 2

    # Center the rectangle in the middle of the image (vertically centered slightly above middle)
    rect_left = (width - rect_width) // 2
    rect_top = (height - rect_height) // 2 - height // 10 + 25
    rect_right = rect_left + rect_width
    rect_bottom = rect_top + rect_height

    # Draw #ffdf00 rounded rectangle background
    corner_radius = 16
    draw.rounded_rectangle(
        [(rect_left, rect_top), (rect_right, rect_bottom)],
        radius=corner_radius,
        fill=(255, 223, 0, 255),
    )

    # Draw bold black text centered in the rectangle
    text_x = rect_left + horizontal_padding
    text_y = rect_top + vertical_padding
    draw.text((text_x, text_y), display_title, fill=(0, 0, 0, 255), font=font)

    if image.mode != "RGBA":
        image = image.convert("RGBA")
    result = Image.alpha_composite(image, overlay)
    result = result.convert("RGB")
    result.save(output_path, "JPEG", quality=90)

    return output_path


async def generate_cover(
    video_path: str,
    clip: Clip,
    task_id: str,
) -> str:
    """Generate a cover image for a clip: extract frame + add title overlay."""
    cover_dir = COVER_DIR / task_id
    cover_dir.mkdir(parents=True, exist_ok=True)

    frame_time = clip.start_time
    raw_frame_path = str(cover_dir / f"clip_{clip.clip_index}_raw.jpg")
    await extract_frame_at(video_path, frame_time, raw_frame_path)

    title = clip.title or f"片段 {clip.clip_index + 1}"
    cover_output_path = str(cover_dir / f"clip_{clip.clip_index}_cover.jpg")
    _add_title_overlay(raw_frame_path, title, cover_output_path)

    try:
        os.remove(raw_frame_path)
    except OSError:
        pass

    return cover_output_path
