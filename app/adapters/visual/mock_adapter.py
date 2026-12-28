from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from app.adapters.base import BaseVisualAdapter

class MockVisualAdapter(BaseVisualAdapter):
    async def generate_image(self, prompt: str, output_path: Path, aspect_ratio: str = "9:16") -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        width, height = (1080, 1920) if aspect_ratio == "9:16" else (1920, 1080)
        
        # Create aesthetic gradient-like vertical frame
        img = Image.new("RGB", (width, height), color=(20, 24, 35))
        draw = ImageDraw.Draw(img)
        
        # Draw a decorative border and central card
        draw.rectangle([40, 40, width - 40, height - 40], outline=(79, 70, 229), width=8)
        draw.rectangle([80, 300, width - 80, height - 300], fill=(30, 41, 59), outline=(99, 102, 241), width=4)
        
        # Add informative text onto image
        title = "AI SCENE PREVIEW (MOCK ADAPTER)"
        draw.text((120, 350), title, fill=(244, 244, 245))
        
        # Wrap prompt lines
        words = prompt.split()
        lines = []
        cur_line = []
        for w in words:
            cur_line.append(w)
            if len(" ".join(cur_line)) > 30:
                lines.append(" ".join(cur_line))
                cur_line = []
        if cur_line:
            lines.append(" ".join(cur_line))
            
        y = 480
        draw.text((120, y), "Prompt:", fill=(147, 197, 253))
        y += 50
        for line in lines[:8]:
            draw.text((120, y), line, fill=(226, 232, 240))
            y += 40
            
        draw.text((120, height - 400), "Aspect Ratio: 9:16 (1080x1920)", fill=(161, 161, 170))
        draw.text((120, height - 350), f"File: {output_path.name}", fill=(52, 211, 153))

        img.save(output_path, "PNG")
        return output_path
