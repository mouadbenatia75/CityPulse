import random
from PIL import Image

CATEGORY_AI_MAP = {
    "Voirie & Nids-de-poule": ("Dégradation chaussée détectée (Asphalte fissuré)", 0.94, "Haute"),
    "Éclairage public": ("Lampadaire défectueux / absence de luminosité", 0.89, "Moyenne"),
    "Déchets & Propreté": ("Accumulation de déchets urbains détectée", 0.96, "Haute"),
    "Espaces verts": ("Végétation envahissante / arbre endommagé", 0.87, "Basse"),
    "Eau & Assainissement": ("Fuite d'eau / bouche d'égout obstruée", 0.92, "Critique"),
}

def analyze_report_image(image_path: str | None, category: str) -> tuple[str, float, str]:
    """
    Simule l'inférence d'un modèle de vision artificielle (PyTorch / OpenCV)
    sur l'image capturée et retourne (diagnostic, confiance, priorité_suggérée).
    """
    base_label, base_conf, priority = CATEGORY_AI_MAP.get(
        category, ("Anomalie urbaine détectée", 0.85, "Moyenne")
    )
    if image_path:
        try:
            with Image.open(image_path) as img:
                w, h = img.size
                res_info = f" [{w}x{h}px vérifié]"
                conf = round(min(0.99, base_conf + random.uniform(-0.02, 0.03)), 2)
                return f"{base_label}{res_info}", conf, priority
        except Exception:
            pass
    return f"{base_label} (Analyse textuelle)", round(base_conf - 0.05, 2), priority
