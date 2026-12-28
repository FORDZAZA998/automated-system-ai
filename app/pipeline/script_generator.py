import json
from pathlib import Path
from typing import Dict, Any, List
from app.adapters import get_llm_adapter
from app.core.config import settings

async def generate_and_save_script(clip_id: str, product_info: Dict[str, Any]) -> List[Dict[str, Any]]:
    adapter = get_llm_adapter()
    scenes = await adapter.generate_script(product_info)
    
    # Save script to temp_assets/{clip_id}/script.json
    temp_dir = settings.path("temp_assets") / clip_id
    temp_dir.mkdir(parents=True, exist_ok=True)
    script_file = temp_dir / "script.json"
    
    with open(script_file, "w", encoding="utf-8") as f:
        json.dump({"clip_id": clip_id, "product": product_info, "scenes": scenes}, f, ensure_ascii=False, indent=2)
        
    return scenes
