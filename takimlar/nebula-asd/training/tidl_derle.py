"""
T-09: CNN evrişim omurgasını TIDL için INT8 derler (G-04, G-21).

Tam model (iki giriş, 2D kuyruk) 19 Ara derlemesinde ağ optimizasyonunda hata verdi; omurga TIDL'de, baş CPU'da
(training/onnx_bol.py, src/cnn_cikarim.py).
  --omurga gap     model/cnn_omurga.onnx        -> model/tidl/          (varsayılan)
  --omurga gapsiz  model/cnn_omurga_gapsiz.onnx -> model/tidl_gapsiz/   (yedek: GlobalAveragePool CPU'da)

Girdi:
  model/cnn_omurga*.onnx    FP32 omurga (training/onnx_bol.py)
  model/kalibrasyon.npz     100 eğitim penceresi (sınıf başına 20): 'spektrum' (100,6,1,256), 'oznitelik' (100,16);
                            ön işlenmiş (standardize) girişler. Derleyici bunlarla her katmanın değer aralığını ölçer
                            ve FP32 -> INT8 ölçeklerini belirler.
Ortam: edgeai-tidl-tools (SDK 11.0 ile aynı sürüm) kurulu; TIDL_TOOLS_PATH tanımlı; TIDL destekli onnxruntime.
  Genelde x86 PC'de (Docker) çalışır; kartta derleme desteklenmiyorsa hata verir.

Kullanım:  TIDL_TOOLS_PATH=... python3 training/tidl_derle.py [--omurga gapsiz] [--basit] [--kare N] [--hata-ayikla]
Sonra kartta karşılaştırma:
  NEBULA_SAGLAYICI=cpu  TEST_SETI=test-seti CIKTI_DIZINI=/tmp/cpu  bash degerlendir.sh
  NEBULA_SAGLAYICI=tidl TEST_SETI=test-seti CIKTI_DIZINI=/tmp/tidl bash degerlendir.sh
"""

import argparse
import os
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import onnxruntime as rt

KOK = Path(__file__).resolve().parents[1]
KALIB = KOK / "model" / "kalibrasyon.npz"
OMURGALAR = {"gap": ("cnn_omurga.onnx", "tidl"), "gapsiz": ("cnn_omurga_gapsiz.onnx", "tidl_gapsiz")}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--omurga", choices=OMURGALAR, default="gap")
    a.add_argument("--hata-ayikla", action="store_true", help="debug_level 2: TIDL'in ayrıntılı çıktısı")
    a.add_argument("--kare", type=int, default=25, help="kalibrasyon penceresi sayısı (sınıf başına dengeli seçilir)")
    a.add_argument("--yineleme", type=int, default=3, help="advanced_options:calibration_iterations")
    a.add_argument("--basit", action="store_true",
                   help="accuracy_level 0: tek geçişli basit kalibrasyon (gelişmiş/yinelemeli kalibrasyon takılırsa)")
    args = a.parse_args()
    MODEL = KOK / "model" / OMURGALAR[args.omurga][0]
    ARTEFAKT = KOK / "model" / OMURGALAR[args.omurga][1]
    if "TIDL_TOOLS_PATH" not in os.environ:
        sys.exit("TIDL_TOOLS_PATH tanımlı değil (edgeai-tidl-tools kurulumunun tidl_tools klasörü).")
    if "TIDLCompilationProvider" not in rt.get_available_providers():
        sys.exit(f"Bu onnxruntime'da TIDLCompilationProvider yok: {rt.get_available_providers()}")
    k = np.load(KALIB)
    # kalibrasyon.npz sınıf başına 20'şer pencere sırayla tutar; her sınıftan eşit sayıda al
    toplam = len(k["spektrum"])
    sec = np.concatenate([np.arange(c * 20, c * 20 + max(1, args.kare // 5)) for c in range(toplam // 20)])[:args.kare]
    n = len(sec)
    if ARTEFAKT.exists():
        shutil.rmtree(ARTEFAKT)
    ARTEFAKT.mkdir(parents=True)
    secenek = {
        "tidl_tools_path": os.environ["TIDL_TOOLS_PATH"],
        "artifacts_folder": str(ARTEFAKT),
        "tensor_bits": 8,
        "accuracy_level": 0 if args.basit else 1,
        "debug_level": 2 if args.hata_ayikla else 0,
        "advanced_options:calibration_frames": n,
        "advanced_options:calibration_iterations": args.yineleme,
    }
    oturum = rt.InferenceSession(str(MODEL), providers=["TIDLCompilationProvider", "CPUExecutionProvider"],
                                 provider_options=[secenek, {}], sess_options=rt.SessionOptions())
    girisler = [g.name for g in oturum.get_inputs()]
    t0 = time.time()
    print(f"Kalibrasyon: {n} pencere, {args.yineleme} yineleme (bu küçük modelde birkaç dakikayı geçmemeli)", flush=True)
    for j, i in enumerate(sec, 1):   # her pencere bir kez geçirilir; derleme son pencerede / oturum kapanınca biter
        oturum.run(None, {ad: k[ad][i:i + 1].astype(np.float32) for ad in girisler})
        print(f"  pencere {j}/{n}  ({time.time() - t0:.0f} s)", flush=True)
    del oturum
    print(f"Derleme bitti: {time.time() - t0:.0f} s", flush=True)
    dosyalar = sorted(p.name for p in ARTEFAKT.rglob("*") if p.is_file())
    print(f"Artefaktlar ({len(dosyalar)}): {', '.join(dosyalar)}")
    izinli = ARTEFAKT / "allowedNode.txt"
    if izinli.exists():
        print("TIDL'e verilen düğümler (allowedNode.txt):\n" + izinli.read_text())


if __name__ == "__main__":
    main()
