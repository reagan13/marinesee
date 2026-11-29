from __future__ import annotations

import subprocess
from pathlib import Path

import cv2
import numpy as np

from opencv_pilot_render import create_render_invoker, write_json


def render_batch_sheet(render_script: Path, repo: Path, row, output: Path, crops) -> Path:
    payload = {
        "original": str(repo / row["source"]),
        "folder": str(output),
        "photo": {"id": row["id"], "species": row["species"], "source": row["source"], "reason": ""},
        "crops": crops,
    }
    input_json = output / f"{row['id']}-sheet-input.json"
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
    input_json.unlink()
    sheet = output / f"{row['id']}-review.jpg"
    image = cv2.imread(str(sheet))
    if image is None:
        raise RuntimeError(f"missing review sheet {sheet}")
    legend_height = 40
    canvas = np.full((image.shape[0] + legend_height, image.shape[1], 3), 255, np.uint8)
    canvas[: image.shape[0]] = image
    cv2.putText(
        canvas,
        "OpenCV proposals only - proposed status; visual human review required",
        (12, image.shape[0] + 27),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (40, 40, 40),
        1,
        cv2.LINE_AA,
    )
    cv2.imwrite(str(sheet), canvas, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
    return sheet
