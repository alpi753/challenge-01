"""
T-09: model/cnn.onnx'u TIDL için INT8 derler (G-04, G-21). Çıktı: model/tidl/ (artefaktlar).

Girdi:
  model/cnn.onnx            FP32 model (training/cnn.py)
  model/kalibrasyon.npz     100 eğitim penceresi (sınıf başına 20): 'spektrum' (100,6,1,256), 'oznitelik' (100,16);
                            ön işlenmiş (standardize) girişler. Derleyici bunlarla her katmanın değer aralığını ölçer
                            ve FP32 -> INT8 ölçeklerini belirler.
Ortam: edgeai-tidl-tools (SDK 11.0 ile aynı sürüm) kurulu; TIDL_TOOLS_PATH tanımlı; TIDL destekli onnxruntime.
  Genelde x86 PC'de (Docker) çalışır; kartta derleme desteklenmiyorsa hata verir.

Kullanım:  TIDL_TOOLS_PATH=... python3 training/tidl_derle.py
Sonra kartta karşılaştırma:
  NEBULA_SAGLAYICI=cpu  TEST_SETI=test-seti CIKTI_DIZINI=/tmp/cpu  bash degerlendir.sh
  NEBULA_SAGLAYICI=tidl TEST_SETI=test-seti CIKTI_DIZINI=/tmp/tidl bash degerlendir.sh
"""

import os
import shutil
import sys
from pathlib import Path

import numpy as np
import onnxruntime as rt

KOK = Path(__file__).resolve().parents[1]
MODEL = KOK / "model" / "cnn.onnx"
ARTEFAKT = KOK / "model" / "tidl"
KALIB = KOK / "model" / "kalibrasyon.npz"


def main():
    if "TIDL_TOOLS_PATH" not in os.environ:
        sys.exit("TIDL_TOOLS_PATH tanımlı değil (edgeai-tidl-tools kurulumunun tidl_tools klasörü).")
    if "TIDLCompilationProvider" not in rt.get_available_providers():
        sys.exit(f"Bu onnxruntime'da TIDLCompilationProvider yok: {rt.get_available_providers()}")
    k = np.load(KALIB)
    n = len(k["spektrum"])
    if ARTEFAKT.exists():
        shutil.rmtree(ARTEFAKT)
    ARTEFAKT.mkdir(parents=True)
    secenek = {
        "tidl_tools_path": os.environ["TIDL_TOOLS_PATH"],
        "artifacts_folder": str(ARTEFAKT),
        "tensor_bits": 8,
        "accuracy_level": 1,
        "debug_level": 0,
        "advanced_options:calibration_frames": n,
        "advanced_options:calibration_iterations": 3,
    }
    oturum = rt.InferenceSession(str(MODEL), providers=["TIDLCompilationProvider", "CPUExecutionProvider"],
                                 provider_options=[secenek, {}], sess_options=rt.SessionOptions())
    for i in range(n):          # kalibrasyon: her pencere bir kez geçirilir, derleme oturum kapanınca tamamlanır
        oturum.run(None, {"spektrum": k["spektrum"][i:i + 1].astype(np.float32),
                          "oznitelik": k["oznitelik"][i:i + 1].astype(np.float32)})
    del oturum
    dosyalar = sorted(p.name for p in ARTEFAKT.rglob("*") if p.is_file())
    print(f"Artefaktlar ({len(dosyalar)}): {', '.join(dosyalar)}")
    izinli = ARTEFAKT / "allowedNode.txt"
    if izinli.exists():
        print("TIDL'e verilen düğümler (allowedNode.txt):\n" + izinli.read_text())


if __name__ == "__main__":
    main()
