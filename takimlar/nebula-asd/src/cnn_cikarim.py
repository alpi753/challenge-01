"""
CNN çıkarımı (ONNX Runtime). TIDL artefaktları varsa ve TIDLExecutionProvider kullanılabiliyorsa evrişim
katmanları hızlandırıcıda (C7x/MMA, INT8) çalışır; yoksa CPU'da (FP32). Ön işleme (spektrum, orijin farkı,
standardizasyon) CPU'da, numpy ile yapılır (src/onisleme.py).

Saglayıcı seçimi: NEBULA_SAGLAYICI=tidl | cpu | otomatik (varsayılan otomatik: model/tidl/ varsa TIDL denenir).
"""

import json
import os
from pathlib import Path

import numpy as np

from onisleme import spektrum


class CNN:
    def __init__(self, model_dizini):
        import onnxruntime as ort
        d = Path(model_dizini)
        self.ayar = json.loads((d / "cnn.json").read_text(encoding="utf-8"))
        self.norm_ort = np.asarray(self.ayar["norm_ort"], np.float32)[:, None]
        self.norm_olcek = np.asarray(self.ayar["norm_olcek"], np.float32)[:, None]
        self.oz_ort = np.asarray(self.ayar["oz_ort"], np.float32)
        self.oz_olcek = np.asarray(self.ayar["oz_olcek"], np.float32)
        self.oz_sutun = self.ayar["oz_sutunlar"]
        istek = os.environ.get("NEBULA_SAGLAYICI", "otomatik")
        artefakt = d / "tidl"
        mevcut = ort.get_available_providers()
        self.tidl = (istek in ("tidl", "otomatik") and artefakt.is_dir() and "TIDLExecutionProvider" in mevcut)
        if istek == "tidl" and not self.tidl:
            raise RuntimeError(f"TIDL istendi ama kullanılamıyor (artefakt: {artefakt.is_dir()}, sağlayıcılar: {mevcut})")
        if self.tidl:
            saglayici = ["TIDLExecutionProvider", "CPUExecutionProvider"]
            secenek = [{"artifacts_folder": str(artefakt), "debug_level": 0}, {}]
        else:
            saglayici, secenek = ["CPUExecutionProvider"], [{}]
        self.oturum = ort.InferenceSession(str(d / "cnn.onnx"), providers=saglayici, provider_options=secenek)

    def referans(self, pencereler, fs):
        """Orijin referansı: referans pencerelerinin spektrum ortalaması. pencereler: [(ham, pwm, vbat), ...]"""
        return np.mean([spektrum(h, fs) for h, _, _ in pencereler], axis=0)

    def girisler(self, ham, fs, ref_spektrum, oznitelik_farki):
        s = (spektrum(ham, fs) - ref_spektrum - self.norm_ort) / self.norm_olcek
        q = (np.asarray(oznitelik_farki, np.float32)[self.oz_sutun] - self.oz_ort) / self.oz_olcek
        return {"spektrum": s[None, :, None, :].astype(np.float32), "oznitelik": q[None].astype(np.float32)}

    def tahmin(self, girisler):
        return int(np.argmax(self.oturum.run(None, girisler)[0][0]))
