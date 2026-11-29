from __future__ import annotations

import json
import subprocess
from pathlib import Path

import cv2
import numpy as np


def write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def create_render_invoker(path: Path, renderer: Path) -> None:
    path.write_text(
        "param([string]$InputJson)\n"
        "$ErrorActionPreference='Stop'\n"
        "Add-Type -AssemblyName System.Drawing\n"
        f". '{renderer}'\n"
        "$p = Get-Content -LiteralPath $InputJson -Raw | ConvertFrom-Json\n"
        "$bitmap = [Drawing.Bitmap]::new($p.original)\n"
        "try {\n"
        "  $crops = @($p.crops | ForEach-Object { [pscustomobject]@{ file=$_.file; number=[string]$_.number; bounds=[int[]]$_.bounds } })\n"
        "  Save-CropSheet $bitmap $crops $p.folder $p.photo\n"
        "} finally { $bitmap.Dispose() }\n",
        encoding="utf-8",
    )


def render_sheet(render_script: Path, repo: Path, photo, sheet_dir: Path, crops) -> Path:
    payload = {
        "original": str(repo / photo["source"]),
        "folder": str(sheet_dir),
        "photo": {"id": photo["id"], "species": photo["species"], "source": photo["source"], "reason": ""},
        "crops": crops,
    }
    input_json = sheet_dir / "sheet-input.json"
    write_json(input_json, payload)
    subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(render_script),
            "-InputJson",
            str(input_json),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    sheet = sheet_dir / f"{photo['id']}-review.jpg"
    image = cv2.imread(str(sheet))
    if image is None:
        raise RuntimeError(f"missing review sheet {sheet}")
    legend_height = 48
    canvas = np.full((image.shape[0] + legend_height, image.shape[1], 3), 255, np.uint8)
    canvas[: image.shape[0]] = image
    proposal_count = sum(1 for crop in crops if not str(crop["number"]).startswith("A"))
    for index in range(proposal_count, len(crops)):
        cx = 680 + 280 * (index % 2)
        cy = 48 + 245 * (index // 2)
        if cy + 230 <= image.shape[0]:
            cv2.rectangle(canvas, (cx - 3, cy - 3), (cx + 268, cy + 230), (0, 190, 240), 2)
    cv2.putText(
        canvas,
        "1..N = OpenCV proposals | A# = approved crops, comparison only | gold outline = approved",
        (12, image.shape[0] + 31),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (40, 40, 40),
        1,
        cv2.LINE_AA,
    )
    cv2.imwrite(str(sheet), canvas, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
    return sheet
