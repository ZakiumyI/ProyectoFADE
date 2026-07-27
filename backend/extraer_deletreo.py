"""
Extractor del dataset de deletreo (2b).

Recorre las imágenes del dataset COCO de Roboflow, le pasa MediaPipe Hands a cada
una (recortando por la caja anotada), extrae los 21 landmarks, los normaliza con
preprocesador_mano y guarda todo en un .npz listo para entrenar el clasificador.

Requisitos:
    pip install mediapipe opencv-python numpy

Uso:
    python extraer_deletreo.py                       # usa datasets/deletreo
    python extraer_deletreo.py --dataset <ruta> --salida data/deletreo/deletreo.npz

Salida (npz): X_train,y_train, X_valid,y_valid, X_test,y_test, clases
Las imágenes donde MediaPipe no encuentra mano se descartan (es normal).
"""
import os
import json
import glob
import argparse
import numpy as np

from preprocesador_mano import procesar_mano, DIM_MANO


def _cargar_coco(split_dir):
    # el json de Roboflow se llama _annotations.coco.json
    ruta = os.path.join(split_dir, "_annotations.coco.json")
    if not os.path.exists(ruta):
        # por si el nombre varía, tomamos el primer .json
        candidatos = glob.glob(os.path.join(split_dir, "*.json"))
        if not candidatos:
            raise FileNotFoundError(f"No hay JSON de anotaciones en {split_dir}")
        ruta = candidatos[0]
    with open(ruta, "r", encoding="utf-8") as f:
        return json.load(f)


def _mapa_categorias(coco):
    # id -> nombre. Roboflow suele meter una supercategoría; usamos el nombre tal cual.
    return {c["id"]: c["name"] for c in coco["categories"]}


def procesar_split(split_dir, hands, cats):
    coco = _cargar_coco(split_dir)
    cat_nombre = _mapa_categorias(coco)
    imgs = {im["id"]: im for im in coco["images"]}

    X, y = [], []
    total = len(coco["annotations"])
    encontradas = 0

    import cv2
    for i, ann in enumerate(coco["annotations"], 1):
        im = imgs.get(ann["image_id"])
        if im is None:
            continue
        etiqueta = cat_nombre.get(ann["category_id"], str(ann["category_id"]))
        ruta_img = os.path.join(split_dir, im["file_name"])
        img = cv2.imread(ruta_img)
        if img is None:
            continue

        # Recorte por la caja anotada, con margen del 25%
        x, yb, w, h = ann["bbox"]
        mx, my = w * 0.25, h * 0.25
        x0, y0 = max(0, int(x - mx)), max(0, int(yb - my))
        x1, y1 = int(x + w + mx), int(yb + h + my)
        recorte = img[y0:y1, x0:x1]
        if recorte.size == 0:
            continue

        res = hands.process(cv2.cvtColor(recorte, cv2.COLOR_BGR2RGB))
        if not res.multi_hand_landmarks:
            continue
        lm = res.multi_hand_landmarks[0]
        pts = np.array([[p.x, p.y, p.z] for p in lm.landmark], dtype=np.float32)
        X.append(procesar_mano(pts))
        y.append(etiqueta)
        encontradas += 1

        if i % 200 == 0:
            print(f"  {split_dir}: {i}/{total} procesadas, {encontradas} con mano...")

    print(f"  {os.path.basename(split_dir)}: {encontradas}/{total} imágenes con mano detectada.")
    return X, y


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="datasets/deletreo")
    ap.add_argument("--salida", default="data/deletreo/deletreo.npz")
    args = ap.parse_args()

    import mediapipe as mp
    os.makedirs(os.path.dirname(args.salida), exist_ok=True)

    datos = {}
    clases = set()
    with mp.solutions.hands.Hands(static_image_mode=True, max_num_hands=1,
                                  min_detection_confidence=0.3) as hands:
        for split in ["train", "valid", "test"]:
            d = os.path.join(args.dataset, split)
            if not os.path.isdir(d):
                print(f"(sin carpeta {split}, se omite)")
                continue
            X, y = procesar_split(d, hands, clases)
            datos[split] = (X, y)
            clases.update(y)

    clases = sorted(clases)
    idx = {c: i for i, c in enumerate(clases)}
    print(f"\nClases encontradas ({len(clases)}): {clases}")

    guardar = {"clases": np.array(clases)}
    for split, (X, y) in datos.items():
        Xa = np.array(X, dtype=np.float32) if X else np.zeros((0, DIM_MANO), np.float32)
        ya = np.array([idx[c] for c in y], dtype=np.int64) if y else np.zeros((0,), np.int64)
        guardar[f"X_{split}"] = Xa
        guardar[f"y_{split}"] = ya
        # distribución por clase
        if len(ya):
            u, cnt = np.unique(ya, return_counts=True)
            dist = {clases[k]: int(v) for k, v in zip(u, cnt)}
            print(f"  {split}: {len(ya)} muestras | {dist}")

    np.savez_compressed(args.salida, **guardar)
    print(f"\n✅ Guardado en {args.salida}")


if __name__ == "__main__":
    main()
