"""TIDL ortam testi: kare girişli [1,3,32,32] minik CNN (Conv3x3-ReLU-MaxPool x2, Conv-ReLU-GAP).
Bitiyorsa kurulum sağlam, sorun bizim yükseklik=1 girişimizde; takılıyorsa sorun kurulumda.
Kullanım:  python3 tidl_ortam_testi.py    (TIDL_TOOLS_PATH ayarlı olmalı)"""
import os, shutil, sys, time
import numpy as np
import onnx
from onnx import helper, TensorProto, numpy_helper
import onnxruntime as ort

burasi = os.path.dirname(os.path.abspath(__file__))
model_yolu = os.path.join(burasi, "kare_test.onnx")
art = os.path.join(burasi, "kare_test_tidl")
rng = np.random.default_rng(0)

def w(ad, *sekil):
    return numpy_helper.from_array((rng.standard_normal(sekil) * 0.2).astype(np.float32), ad)

dugumler = [
    helper.make_node("Conv", ["x", "W1", "B1"], ["c1"], kernel_shape=[3, 3], pads=[1, 1, 1, 1]),
    helper.make_node("Relu", ["c1"], ["r1"]),
    helper.make_node("MaxPool", ["r1"], ["p1"], kernel_shape=[2, 2], strides=[2, 2]),
    helper.make_node("Conv", ["p1", "W2", "B2"], ["c2"], kernel_shape=[3, 3], pads=[1, 1, 1, 1]),
    helper.make_node("Relu", ["c2"], ["r2"]),
    helper.make_node("MaxPool", ["r2"], ["p2"], kernel_shape=[2, 2], strides=[2, 2]),
    helper.make_node("Conv", ["p2", "W3", "B3"], ["c3"], kernel_shape=[3, 3], pads=[1, 1, 1, 1]),
    helper.make_node("Relu", ["c3"], ["r3"]),
    helper.make_node("GlobalAveragePool", ["r3"], ["g"]),
]
g = helper.make_graph(dugumler, "kare_test",
                      [helper.make_tensor_value_info("x", TensorProto.FLOAT, [1, 3, 32, 32])],
                      [helper.make_tensor_value_info("g", TensorProto.FLOAT, [1, 32, 1, 1])],
                      [w("W1", 16, 3, 3, 3), w("B1", 16), w("W2", 32, 16, 3, 3), w("B2", 32),
                       w("W3", 32, 32, 3, 3), w("B3", 32)])
m = helper.make_model(g, opset_imports=[helper.make_opsetid("", 11)])
m.ir_version = 7
m = onnx.shape_inference.infer_shapes(m, strict_mode=True)
onnx.checker.check_model(m)
onnx.save(m, model_yolu)

shutil.rmtree(art, ignore_errors=True); os.makedirs(art)
n = 5
secenek = {
    "tidl_tools_path": os.environ["TIDL_TOOLS_PATH"],
    "artifacts_folder": art,
    "tensor_bits": 8,
    "accuracy_level": 0,
    "debug_level": 0,
    "advanced_options:calibration_frames": n,
    "advanced_options:calibration_iterations": 1,
}
so = ort.SessionOptions()
oturum = ort.InferenceSession(model_yolu, providers=["TIDLCompilationProvider", "CPUExecutionProvider"],
                              provider_options=[secenek, {}], sess_options=so)
t0 = time.time()
for j in range(n):
    oturum.run(None, {"x": rng.random((1, 3, 32, 32), dtype=np.float32)})
    print(f"  pencere {j + 1}/{n}  ({time.time() - t0:.0f} s)", flush=True)
del oturum
print(f"Derleme bitti: {time.time() - t0:.0f} s", flush=True)
print("Artefaktlar:", sorted(os.listdir(art)))
