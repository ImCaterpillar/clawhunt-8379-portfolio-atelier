# -*- coding: utf-8 -*-
"""Verify scenario identity and anti-duplication traits for order #8379."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    ident = json.loads((ROOT / "scenario_identity.json").read_text(encoding="utf-8"))
    projects = json.loads((ROOT / "01_task_and_materials" / "inputs" / "projects.json").read_text(encoding="utf-8"))
    app_js = (ROOT / "02_reference_solution" / "app.js").read_text(encoding="utf-8")
    checks = {
        "pid_is_8379": ident["pid"] == 8379,
        "scene_is_portfolio": ident["scenario"] == "个人作品集",
        "difficulty_medium": ident["difficulty"] == "medium",
        "has_12_projects": len(projects) == 12,
        "unique_ids": len({p["id"] for p in projects}) == 12,
        "sound_art_categories_only": {p["category"] for p in projects} == {"声音装置", "空间交互", "生成声景"},
        "no_real_estate_fields": all("price" not in p and "district" not in p and "rooms" not in p for p in projects),
        "web_audio_feature_present": "AudioContext" in app_js and "createOscillator" in app_js,
        "localstorage_shortlist_present": "syb_shortlist_v1" in app_js,
    }
    failed = [k for k, ok in checks.items() if not ok]
    print(json.dumps({"pass": not failed, "checks": checks, "slug": ident["slug"]}, ensure_ascii=False, indent=2))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
