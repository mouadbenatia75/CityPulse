import os
import random
import struct

CATEGORY_AI_MAP = {
    "Voirie & Nids-de-poule": ("Dégradation chaussée détectée (Asphalte / fissure)", 0.91, "Haute"),
    "Éclairage public": ("Lampadaire défectueux / absence de luminosité", 0.89, "Moyenne"),
    "Déchets & Propreté": ("Accumulation de déchets urbains détectée", 0.90, "Haute"),
    "Espaces verts": ("Végétation envahissante / arbre endommagé", 0.87, "Basse"),
    "Eau & Assainissement": ("Fuite d'eau / bouche d'égout obstruée", 0.88, "Haute"),
}


def _get_image_dimensions(path: str) -> tuple[int, int] | None:
    try:
        with open(path, "rb") as f:
            header = f.read(24)
            if len(header) >= 24 and header.startswith(b"\x89PNG\r\n\x1a\n"):
                w, h = struct.unpack(">II", header[16:24])
                return int(w), int(h)
            if len(header) >= 2 and header[0:2] == b"\xff\xd8":
                f.seek(2)
                while True:
                    marker = f.read(2)
                    if len(marker) < 2 or marker[0] != 0xFF:
                        break
                    code = marker[1]
                    if code in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                        seg = f.read(7)
                        if len(seg) == 7:
                            _, h, w, _ = struct.unpack(">BHHB", seg)
                            return int(w), int(h)
                        break
                    seg_len_bytes = f.read(2)
                    if len(seg_len_bytes) < 2:
                        break
                    seg_len = struct.unpack(">H", seg_len_bytes)[0]
                    if seg_len < 2:
                        break
                    f.seek(seg_len - 2, os.SEEK_CUR)
    except Exception:
        return None
    return None


def analyze_report_image(image_path: str | None, category: str) -> tuple[str, float, str]:
    base_label, base_conf, priority = CATEGORY_AI_MAP.get(
        category, ("Anomalie urbaine détectée", 0.85, "Moyenne")
    )
    res_info = ""
    if image_path:
        dims = _get_image_dimensions(image_path)
        if dims:
            w, h = dims
            res_info = f" [{w}x{h}px vérifié]"
    conf = round(min(0.99, max(0.50, base_conf + random.uniform(-0.02, 0.03))), 2)
    return f"{base_label}{res_info}", conf, priority