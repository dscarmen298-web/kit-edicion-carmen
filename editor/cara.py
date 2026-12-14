import cv2, json
cap = cv2.VideoCapture('limpio.mp4')
fps = cap.get(cv2.CAP_PROP_FPS)
det = cv2.FaceDetectorYN_create(next(p for p in (__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), 'modelos', 'face_detection_yunet_2023mar.onnx'), 'C:/Users/dscar/.cache/rea-video/models/face_detection_yunet_2023mar.onnx') if __import__('os').path.exists(p)), '', (540, 960), 0.7)
out = []; i = 0
while True:
    ok = cap.grab()
    if not ok: break
    if i % 15 == 0:
        _, f = cap.retrieve()
        _, fs = det.detect(cv2.resize(f, (540, 960)))
        if fs is not None and len(fs):
            x, y, w, h = max(fs[:, :4].tolist(), key=lambda r: r[2] * r[3])
            out.append({'t': round(i / fps, 2), 'x': int(x * 2), 'y': int(y * 2), 'w': int(w * 2), 'h': int(h * 2)})
        else:
            out.append({'t': round(i / fps, 2)})
    i += 1
json.dump(out, open('cara.json', 'w'))
ok = [o for o in out if 'x' in o]
print(len(out), 'muestras', len(ok), 'con cara')
if ok:
    import statistics as st
    print('x', min(o['x'] for o in ok), st.median(o['x'] for o in ok), max(o['x'] + o['w'] for o in ok),
          'y', st.median(o['y'] for o in ok), 'h', st.median(o['h'] for o in ok))
