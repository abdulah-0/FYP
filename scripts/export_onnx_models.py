"""
Exports both the Sensor Random Forest Classifier and the SigLIP2 Vision Fire Classifier
to lightweight ONNX format (with dynamic INT8 quantization for Vision) so the
Raspberry Pi 4B (1GB RAM) can run full AI inference using only `onnxruntime`
without installing PyTorch, Transformers, or scikit-learn.
"""

import json
import os
import sys
from pathlib import Path
import numpy as np

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR / "packages" / "ml-classifier"))
sys.path.insert(0, str(ROOT_DIR / "packages" / "cv-inference"))


def export_sensor_onnx():
    import joblib
    from skl2onnx import convert_sklearn
    from skl2onnx.common.data_types import FloatTensorType

    model_dir = ROOT_DIR / "packages" / "ml-classifier" / "model"
    joblib_path = model_dir / "sensor_classifier.joblib"
    onnx_path = model_dir / "sensor_classifier.onnx"

    if not joblib_path.exists():
        raise FileNotFoundError(f"Missing {joblib_path}. Run packages/ml-classifier/train.py first.")

    pipeline = joblib.load(joblib_path)
    initial_type = [("float_input", FloatTensorType([None, 8]))]
    # Disable zipmap so ONNX outputs clean probability tensor [batch, 4]
    options = {type(pipeline.steps[-1][1]): {"zipmap": False}}
    onnx_model = convert_sklearn(
        pipeline,
        initial_types=initial_type,
        target_opset=15,
        options=options,
    )
    with open(onnx_path, "wb") as f:
        f.write(onnx_model.SerializeToString())

    # Verify parity
    import onnxruntime as ort
    sess = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
    test_x = np.array([
        [24.0, 60.0, 10.0, 0.0, 30.0, 15.0, 0.0, 0.0],   # Safe
        [52.0, 12.0, 28.0, 0.0, 850.0, 600.0, 12.0, -22.0] # Fire
    ], dtype=np.float32)

    sk_probs = pipeline.predict_proba(test_x)
    ort_out = sess.run(None, {"float_input": test_x})
    ort_probs = ort_out[1]
    max_diff = float(np.max(np.abs(sk_probs - ort_probs)))
    size_kb = onnx_path.stat().st_size / 1024.0
    print(f"[Sensor ONNX] Exported {onnx_path} ({size_kb:.1f} KB) | Max prob diff: {max_diff:.6f}")


def export_vision_onnx():
    import torch
    import onnxruntime as ort
    from onnxruntime.quantization import quantize_dynamic, QuantType
    from transformers import AutoModelForImageClassification, SiglipImageProcessorPil

    model_name = "prithivMLmods/Forest-Fire-Detection"
    cache_dir = str(ROOT_DIR / "packages" / "cv-inference" / "model_cache")
    out_dir = ROOT_DIR / "packages" / "cv-inference" / "model"
    out_dir.mkdir(parents=True, exist_ok=True)

    fp32_path = out_dir / "vision_fire_fp32.onnx"
    int8_path = out_dir / "vision_fire_int8.onnx"
    cfg_path = out_dir / "vision_config.json"

    print(f"[Vision ONNX] Loading {model_name} from cache/hub...")
    try:
        processor = SiglipImageProcessorPil.from_pretrained(model_name, cache_dir=cache_dir, local_files_only=True)
        model = AutoModelForImageClassification.from_pretrained(model_name, cache_dir=cache_dir, local_files_only=True)
    except Exception:
        processor = SiglipImageProcessorPil.from_pretrained(model_name, cache_dir=cache_dir)
        model = AutoModelForImageClassification.from_pretrained(model_name, cache_dir=cache_dir)

    model.eval()
    model.to("cpu")

    # Save preprocessing config so runtime needs no transformers library
    size_cfg = getattr(processor, "size", {"height": 224, "width": 224})
    height = int(size_cfg.get("height", 224))
    width = int(size_cfg.get("width", 224))
    image_mean = [float(x) for x in getattr(processor, "image_mean", [0.5, 0.5, 0.5])]
    image_std = [float(x) for x in getattr(processor, "image_std", [0.5, 0.5, 0.5])]
    rescale_factor = float(getattr(processor, "rescale_factor", 1.0 / 255.0))
    id2label = {str(k): str(v) for k, v in getattr(model.config, "id2label", {0: "Fire", 1: "Normal", 2: "Smoke"}).items()}

    with open(cfg_path, "w", encoding="utf-8") as f:
        json.dump({
            "model_name": model_name,
            "height": height,
            "width": width,
            "image_mean": image_mean,
            "image_std": image_std,
            "rescale_factor": rescale_factor,
            "id2label": id2label,
        }, f, indent=2)
    print(f"[Vision ONNX] Saved preprocessing config to {cfg_path} (size={width}x{height})")

    dummy_input = torch.randn(1, 3, height, width, dtype=torch.float32)
    print(f"[Vision ONNX] Exporting FP32 ONNX to {fp32_path}...")
    torch.onnx.export(
        model,
        (dummy_input,),
        str(fp32_path),
        input_names=["pixel_values"],
        output_names=["logits"],
        dynamic_axes={"pixel_values": {0: "batch_size"}, "logits": {0: "batch_size"}},
        opset_version=17,
        do_constant_folding=True,
        dynamo=False,
    )

    print(f"[Vision ONNX] Quantizing to INT8 -> {int8_path}...")
    quantize_dynamic(
        model_input=str(fp32_path),
        model_output=str(int8_path),
        weight_type=QuantType.QUInt8,
    )

    # Clean up large FP32 intermediate file to save disk space
    if fp32_path.exists():
        fp32_path.unlink()

    # Verify INT8 ONNX output against PyTorch
    from PIL import Image
    img = Image.new("RGB", (width, height), color=(220, 90, 20))
    pt_inputs = processor(images=img, return_tensors="pt")
    with torch.no_grad():
        pt_logits = model(**pt_inputs).logits.numpy()
        pt_probs = np.exp(pt_logits) / np.sum(np.exp(pt_logits), axis=1, keepdims=True)

    # Manual numpy preprocessing matching SiglipImageProcessorPil
    arr = np.array(img.resize((width, height), Image.BILINEAR), dtype=np.float32) * rescale_factor
    arr = (arr - np.array(image_mean, dtype=np.float32)) / np.array(image_std, dtype=np.float32)
    arr = np.transpose(arr, (2, 0, 1))[None, ...]  # NCHW

    sess = ort.InferenceSession(str(int8_path), providers=["CPUExecutionProvider"])
    ort_logits = sess.run(["logits"], {"pixel_values": arr})[0]
    ort_probs = np.exp(ort_logits) / np.sum(np.exp(ort_logits), axis=1, keepdims=True)

    size_mb = int8_path.stat().st_size / (1024.0 * 1024.0)
    print(f"[Vision ONNX] Exported {int8_path} ({size_mb:.1f} MB)")
    print(f"[Vision ONNX] PyTorch probs: {np.round(pt_probs[0], 4)} | INT8 ONNX probs: {np.round(ort_probs[0], 4)}")


if __name__ == "__main__":
    export_sensor_onnx()
    export_vision_onnx()
