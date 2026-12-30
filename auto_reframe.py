"""Auto-reframe: turn a wide (16:9) clip into a vertical (9:16) one that follows the speaker's face, like a camera
operator would: it holds still while the face stays near the middle, glides when it leaves, and snaps on hard cuts.

Run with OpenMontage's python (it has OpenCV):
  C:/Users/swari/OpenMontage/.venv/Scripts/python.exe auto_reframe.py in.mp4 -o out.mp4
  ... --start 120 --dur 45          only this part of a long video
  ... --zoom 1.3                    crop tighter than full height (face kept at --eye-line from the top)
  ... --debug                       also writes out_debug.mp4: the wide shot with face boxes, target and crop window
  ... --path-only                   only analyse; write the crop path JSON (out.path.json) and stop
  ... --layout split                streams: facecam (auto-found) stacked on top, gameplay crop below
      --cam x,y,w,h  --split 0.4  --game-x 0.5  --game-zoom 1.2  --divider 6   (see --help)

Detector: YuNet (better, also profiles) when --model points at face_detection_yunet_2023mar.onnx
(assets/models/ is checked by default), else OpenCV's bundled Haar cascades (frontal + both profiles).
No face for a while: the frame holds where it was. No face at all: centre crop.
"""
import argparse, json, math, os, subprocess, sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent
DEFAULT_MODEL = ROOT / "assets" / "models" / "face_detection_yunet_2023mar.onnx"


def probe(path: Path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate:format=duration", "-of", "json", str(path)],
                         capture_output=True, text=True, check=True).stdout
    d = json.loads(out); s = d["streams"][0]
    num, den = (int(x) for x in s["r_frame_rate"].split("/"))
    return int(s["width"]), int(s["height"]), num / den, float(d["format"]["duration"])


def has_audio(path: Path) -> bool:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                          "-of", "csv=p=0", str(path)], capture_output=True, text=True).stdout
    return bool(out.strip())


def frames(path: Path, start: float, dur: float, w: int, h: int, fps: float | None = None):
    """yield BGR frames (h, w, 3) from ffmpeg, optionally resampled to fps and scaled to w x h"""
    vf = f"scale={w}:{h}" + (f",fps={fps}" if fps else "")
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(dur), "-i", str(path), "-vf", vf,
           "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    n = w * h * 3
    try:
        while True:
            buf = p.stdout.read(n)
            if not buf:
                break
            if len(buf) != n:
                raise RuntimeError(f"FFmpeg returned a truncated video frame ({len(buf)} of {n} bytes)")
            yield np.frombuffer(buf, np.uint8).reshape(h, w, 3)
    finally:
        if p.stdout:
            p.stdout.close()
    stderr = p.stderr.read().decode("utf-8", errors="replace") if p.stderr else ""
    code = p.wait()
    if code:
        raise RuntimeError(f"FFmpeg frame decode failed (exit {code}): {stderr[-2000:]}")


class Detector:
    def __init__(self, model: Path | None, w: int, h: int):
        self.yunet = None
        if model and model.exists():
            self.yunet = cv2.FaceDetectorYN.create(str(model), "", (w, h), 0.6, 0.3, 50)
            self.name = "YuNet"
        elif not hasattr(cv2, "CascadeClassifier"):
            sys.exit(f"No face model at {model}, and this OpenCV ({cv2.__version__}) has no Haar cascades. Put "
                     "face_detection_yunet_2023mar.onnx (github.com/opencv/opencv_zoo) in assets/models/.")
        else:
            d = cv2.data.haarcascades
            self.front = cv2.CascadeClassifier(d + "haarcascade_frontalface_default.xml")
            self.prof = cv2.CascadeClassifier(d + "haarcascade_profileface.xml")
            self.name = "Haar"

    def __call__(self, img):
        """faces as [x, y, w, h, score] in this image's pixels"""
        if self.yunet is not None:
            _, f = self.yunet.detect(img)
            return [] if f is None else [[*r[:4], float(r[-1])] for r in f]
        g = cv2.equalizeHist(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY))
        H, W = g.shape
        ms = (max(24, H // 14), max(24, H // 14))
        out = [[*r, 1.0] for r in self.front.detectMultiScale(g, 1.1, 6, minSize=ms)]
        for flip in (False, True):
            gg = cv2.flip(g, 1) if flip else g
            for x, y, w, h in self.prof.detectMultiScale(gg, 1.1, 6, minSize=ms):
                out.append([W - x - w if flip else x, y, w, h, 0.8])
        # merge overlaps (frontal + profile on the same head)
        out.sort(key=lambda r: -r[2] * r[3])
        keep = []
        for r in out:
            cx, cy = r[0] + r[2] / 2, r[1] + r[3] / 2
            if all(abs(cx - (k[0] + k[2] / 2)) > k[2] * 0.6 or abs(cy - (k[1] + k[3] / 2)) > k[3] * 0.6 for k in keep):
                keep.append(r)
        return keep


def analyse(src, start, dur, W, H, afps, det_w, model):
    """sample the clip at afps; per sample: chosen face centre (x, y in source px, or None), face height, cut flag"""
    det_h = int(round(det_w * H / W / 2) * 2)
    det = Detector(model, det_w, det_h)
    sx = W / det_w
    track, prev_gray, cur = [], None, None
    lost = 0
    for i, img in enumerate(frames(src, start, dur, det_w, det_h, afps)):
        gray = cv2.resize(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (64, 36)).astype(np.float32)
        cut = prev_gray is not None and float(np.mean(np.abs(gray - prev_gray))) > 28
        prev_gray = gray
        faces = det(img)
        # sharpness of each face (blurred background faces, posters and TVs lose to the real, in-focus speaker)
        for r in faces:
            x, y, w, h = (int(max(0, v)) for v in r[:4])
            patch = cv2.cvtColor(img[y:y + max(h, 2), x:x + max(w, 2)], cv2.COLOR_BGR2GRAY)
            sharp = float(cv2.Laplacian(cv2.resize(patch, (64, 64)), cv2.CV_32F).var()) if patch.size else 0.0
            r.append(sharp)
        if faces:
            top = max(r[5] for r in faces)
            faces = [r for r in faces if r[5] >= 0.25 * top]          # drop faces far blurrier than the sharpest
        pick = None
        if faces:
            if cur is not None and not cut:
                # keep following the same person: nearest face, if it is plausibly them
                near = min(faces, key=lambda r: math.hypot(r[0] + r[2] / 2 - cur[0], r[1] + r[3] / 2 - cur[1]))
                if math.hypot(near[0] + near[2] / 2 - cur[0], near[1] + near[3] / 2 - cur[1]) < det_w * 0.22:
                    pick = near
            if pick is None and (cur is None or cut or lost > afps * 0.7):
                pick = max(faces, key=lambda r: r[2] * r[3] * r[4] * min(1.0, r[5] / 150))  # big, confident, sharp
        if pick is not None:
            cur = (pick[0] + pick[2] / 2, pick[1] + pick[3] / 2, pick[3])
            lost = 0
            track.append({"t": i / afps, "x": float(cur[0] * sx), "y": float(cur[1] * sx), "fh": float(cur[2] * sx), "cut": bool(cut), "n": len(faces)})
        else:
            lost += 1
            track.append({"t": i / afps, "x": None, "y": None, "fh": None, "cut": bool(cut), "n": len(faces)})
    return track, det.name


def camera_path(track, n_out, fps, W, H, cw, ch, deadzone, omega, eye_line):
    """crop centre per output frame: dead zone + critically damped follow, snap on cuts"""
    ts = np.array([s["t"] for s in track]) if track else np.array([0.0])
    def series(key):
        v = np.array([np.nan if s[key] is None else s[key] for s in track], float) if track else np.array([np.nan])
        if np.all(np.isnan(v)):
            return None
        idx = np.where(~np.isnan(v))[0]
        v[: idx[0]] = v[idx[0]]                     # before the first face: take its position
        for i in range(1, len(v)):                  # gaps: hold the last known position
            if np.isnan(v[i]):
                v[i] = v[i - 1]
        # despike: median of 3
        if len(v) >= 3:
            v = np.concatenate([[v[0]], np.median(np.stack([v[:-2], v[1:-1], v[2:]]), axis=0), [v[-1]]])
        return v
    xs, ys = series("x"), series("y")
    cuts = {int(round(s["t"] * fps)) for s in track if s["cut"]}
    t_out = np.arange(n_out) / fps
    tx = np.interp(t_out, ts, xs) if xs is not None else np.full(n_out, W / 2)
    ty = np.interp(t_out, ts, ys) if ys is not None else np.full(n_out, H / 2)
    # vertical target: the face sits at eye_line from the top of the crop
    ty = ty + ch * (0.5 - eye_line)
    lo_x, hi_x, lo_y, hi_y = cw / 2, W - cw / 2, ch / 2, H - ch / 2
    cx, cy, vx, vy = float(np.clip(tx[0], lo_x, hi_x)), float(np.clip(ty[0], lo_y, hi_y)), 0.0, 0.0
    dt, dz = 1 / fps, deadzone * cw
    path = []
    for i in range(n_out):
        gx, gy = float(np.clip(tx[i], lo_x, hi_x)), float(np.clip(ty[i], lo_y, hi_y))
        if i in cuts or any(abs(i - c) <= 1 for c in cuts):
            cx, cy, vx, vy = gx, gy, 0.0, 0.0          # hard cut in the source: cut with it
        else:
            # only chase the part of the error outside the dead zone, so small head moves do not move the frame
            ex = gx - cx; ex = 0.0 if abs(ex) < dz else ex - math.copysign(dz, ex)
            ey = gy - cy; ey = 0.0 if abs(ey) < dz * 0.6 else ey - math.copysign(dz * 0.6, ey)
            ax = omega * omega * ex - 2 * omega * vx; ay = omega * omega * ey - 2 * omega * vy
            vx += ax * dt; vy += ay * dt
            cx += vx * dt; cy += vy * dt
        cx, cy = min(max(cx, lo_x), hi_x), min(max(cy, lo_y), hi_y)
        path.append((cx, cy))
    return path


def find_facecam(src, start, dur, W, H, det_w, model, n_samples=90):
    """Find a streamer's facecam overlay: the face that stays in one spot, then the overlay box around it,
    snapped to the strongest persistent straight edges (the overlay border) or to the screen edge it touches."""
    det_h = int(round(det_w * H / W / 2) * 2)
    det = Detector(model, det_w, det_h)
    afps = max(0.5, min(6.0, n_samples / max(dur, 1)))
    faces, ex, ey, n = [], None, None, 0
    for i, img in enumerate(frames(src, start, dur, det_w, det_h, afps)):
        g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
        gx, gy = np.abs(cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)), np.abs(cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3))
        ex = gx if ex is None else ex + gx
        ey = gy if ey is None else ey + gy
        n += 1
        for r in det(img):
            x, y, w, h = (int(max(0, v)) for v in r[:4])
            patch = g[y:y + max(h, 2), x:x + max(w, 2)]
            patch = cv2.resize(patch, (32, 32)) if patch.size else np.zeros((32, 32), np.float32)
            faces.append((i, r[0] + r[2] / 2, r[1] + r[3] / 2, r[3], patch))
    if not faces:
        return None
    ex /= n; ey /= n
    # the facecam face: a face that stays in one spot (game characters move around) AND is alive
    # (a painted face in cover art, a poster or a paused menu is perfectly still)
    pts = np.array([f[1:3] for f in faces])
    near = [np.where(np.hypot(*(pts - p).T) < det_w * 0.04)[0] for p in pts]
    nhits = [len({faces[j][0] for j in near[k]}) for k in range(len(faces))]
    groups, seen = [], []
    for k in sorted(range(len(faces)), key=lambda k: -nhits[k]):
        if any(math.hypot(*(pts[k] - pts[s])) < det_w * 0.04 for s in seen):
            continue
        seen.append(k)
        mem = sorted(near[k], key=lambda j: faces[j][0])
        motion = float(np.mean([np.mean(np.abs(faces[a][4] - faces[b][4])) for a, b in zip(mem, mem[1:])])) if len(mem) > 1 else 0.0
        groups.append((nhits[k], motion, near[k]))
        if os.environ.get("REFRAME_DEBUG"):
            print(f"  face group at {pts[k][0] * W / det_w:.0f},{pts[k][1] * W / det_w:.0f}: {nhits[k]} samples, motion {motion:.1f}")
    top_motion = max(gr[1] for gr in groups)
    live = [gr for gr in groups if gr[1] > max(2.0, 0.5 * top_motion)]
    if not live:
        print("note: no face here moves at all (only still pictures?)")
    hits, motion, group = max(live or groups, key=lambda gr: gr[0])
    still = set() if not live else {int(j) for gr in groups if gr not in live for j in gr[2]}
    with_face = len({f[0] for j, f in enumerate(faces) if j not in still})
    # a facecam face is in the same spot nearly every time a live face is seen at all (a moving face is not)
    if hits < 0.2 * n or hits < 0.6 * with_face:
        return None
    fx, fy = np.median(pts[group], axis=0)
    fh = float(np.median([faces[j][3] for j in group]))

    # candidate border lines on each side of the face: peaks of the time-averaged edge map, plus the screen edge
    def peaks(profile, lo, k=6, gap=6):
        order, keep = np.argsort(profile)[::-1], []
        for i in order:
            if all(abs(i - j) > gap for j in keep):
                keep.append(int(i))
            if len(keep) == k:
                break
        return [lo + i for i in keep]

    ra, rb = int(max(0, fy - 0.35 * fh)), int(min(det_h, fy + 0.35 * fh))     # rows beside the face
    ca, cb = int(max(0, fx - 0.35 * fh)), int(min(det_w, fx + 0.35 * fh))     # columns above/below it
    rng = {0: (fx - 3.2 * fh, fx - 0.35 * fh), 2: (fx + 0.35 * fh, fx + 3.2 * fh),
           1: (fy - 1.6 * fh, fy - 0.35 * fh), 3: (fy + 0.35 * fh, fy + 1.6 * fh)}
    cands = {}
    for side, (lo, hi) in rng.items():
        lim = det_w if side in (0, 2) else det_h
        edge = 0 if side < 2 else lim
        l, h = int(max(1, lo)), int(min(lim - 2, hi))
        c = []
        if h > l:
            prof = (np.median(ex[ra:rb, l:h], axis=0) if side in (0, 2) else np.median(ey[l:h, ca:cb], axis=1))
            c = peaks(prof, l)
        if lo <= 1 or hi >= lim - 2:
            c.append(edge)                                  # the cam may sit flush against the screen edge
        cands[side] = c or [int(np.clip((lo + hi) / 2, 0, lim))]
    scale = float(np.median(ex) + np.median(ey)) + 1.0

    def strength(side, pos, x0, y0, x1, y1):
        """how continuous the border is along this side's whole length (median, so a few strong spots don't count)"""
        if pos in (0, det_w if side in (0, 2) else det_h):
            return 0.8                                      # screen edge: as good as a fairly clear border
        if side in (0, 2):
            seg = ex[int(y0) + 2:int(y1) - 2, min(int(pos), det_w - 1)]
        else:
            seg = ey[min(int(pos), det_h - 1), int(x0) + 2:int(x1) - 2]
        s = float(np.median(seg)) if seg.size else 0.0
        return s / (s + 3 * scale)

    best_box, best = None, -1.0
    for x0 in cands[0]:
        for x1 in cands[2]:
            for y0 in cands[1]:
                for y1 in cands[3]:
                    w, h = x1 - x0, y1 - y0
                    if w < 8 or h < 8:
                        continue
                    ar = w / h
                    p_ar = 1.0 if 1.0 <= ar <= 2.0 else math.exp(-(math.log(ar / (1.0 if ar < 1 else 2.0))) ** 2 / 0.08)
                    sc = np.mean([strength(0, x0, x0, y0, x1, y1), strength(2, x1, x0, y0, x1, y1),
                                  strength(1, y0, x0, y0, x1, y1), strength(3, y1, x0, y0, x1, y1)]) * p_ar
                    if sc > best:
                        best, best_box = sc, (x0, y0, x1, y1)
    box = best_box
    s = W / det_w
    x0, y0, x1, y1 = (v * s for v in box)
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    return {"box": [float(x0), float(y0), float(x1 - x0), float(y1 - y0)],
            "face": [float(fx * s), float(fy * s), float(fh * s)], "hits": hits, "samples": n,
            "detector": det.name}


def cover_crop(x, y, w, h, aspect, cx, cy):
    """largest window of the given aspect inside (x, y, w, h), centred near (cx, cy)"""
    if w / h > aspect:
        cw, ch = h * aspect, h
    else:
        cw, ch = w, w / aspect
    x0 = min(max(cx - cw / 2, x), x + w - cw)
    y0 = min(max(cy - ch / 2, y), y + h - ch)
    return int(round(x0)), int(round(y0)), int(cw), int(ch)


def split_layout(a, src, W, H, fps, dur, out, ow, oh):
    """facecam on top, gameplay below"""
    if a.cam:
        x, y, w, h = (float(v) for v in a.cam.split(","))
        cam = {"box": [x, y, w, h], "face": [x + w / 2, y + h * 0.42, h / 3], "detector": "manual"}
        print(f"facecam (given): {x:.0f},{y:.0f} {w:.0f}x{h:.0f}")
    else:
        cam = find_facecam(src, a.start, dur, W, H, min(a.det_width, W), a.model)
        if cam is None:
            sys.exit("No facecam found (no face that stays in one place). Give it by hand: --cam x,y,w,h in source pixels.")
        x, y, w, h = cam["box"]
        print(f"facecam ({cam['detector']}, face in {cam['hits']}/{cam['samples']} samples): "
              f"{x:.0f},{y:.0f} {w:.0f}x{h:.0f}  (use --cam {x:.0f},{y:.0f},{w:.0f},{h:.0f} to fix it)")
    x, y, w, h = cam["box"]
    ins = a.cam_inset
    x, y, w, h = x + w * ins, y + h * ins, w * (1 - 2 * ins), h * (1 - 2 * ins)     # drop the overlay border
    top_h = int(round(oh * a.split / 2) * 2); bot_h = oh - top_h
    fx, fy, fh = cam["face"]
    cam_win = cover_crop(x, y, w, h, ow / top_h, fx, fy + fh * 0.1)
    gh = H / max(a.game_zoom, 1.0); gw = gh * ow / bot_h
    if gw > W:
        gw = W; gh = W * bot_h / ow
    gx0 = min(max(W * a.game_x - gw / 2, 0), W - gw); gy0 = int(round((H - gh) / 2))
    # keep the facecam out of the gameplay half: nudge sideways if a small move clears it
    cx0, cy0, cw0, ch0 = cam["box"]
    if cy0 < gy0 + gh and cy0 + ch0 > gy0 and cx0 < gx0 + gw and cx0 + cw0 > gx0:
        right = cx0 + cw0 - gx0                  # shift right to clear a cam on the left
        left = gx0 + gw - cx0                    # shift left to clear a cam on the right
        for move in sorted((right, -left), key=abs):
            if abs(move) <= 0.25 * gw and 0 <= gx0 + move <= W - gw:
                gx0 += move
                print(f"gameplay crop nudged {move:+.0f} px to keep the facecam out")
                break
        else:
            print("note: the facecam overlaps the gameplay crop; try --game-x or --game-zoom")
    gx0 = int(round(gx0))
    game_win = (gx0, gy0, int(gw), int(gh))
    print(f"top {ow}x{top_h} <- cam {cam_win[2]}x{cam_win[3]} | bottom {ow}x{bot_h} <- game {game_win[2]}x{game_win[3]}")
    pj = out.with_suffix(".layout.json")
    pj.write_text(json.dumps({"source": str(src), "start": a.start, "dur": dur, "cam": cam,
                              "cam_window": cam_win, "game_window": game_win, "split": a.split}))
    if a.path_only:
        print(f"layout -> {pj}"); return

    enc = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{ow}x{oh}", "-r", f"{fps}", "-i", "-"]
    if has_audio(src):
        enc += ["-ss", str(a.start), "-t", str(dur), "-i", str(src), "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k"]
    enc += ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-shortest", str(out)]
    p = subprocess.Popen(enc, stdin=subprocess.PIPE)
    n_out = int(round(dur * fps))

    def fit(img, win, size):
        x0, y0, w0, h0 = win
        c = img[y0:y0 + h0, x0:x0 + w0]
        return cv2.resize(c, size, interpolation=cv2.INTER_LANCZOS4 if size[0] > w0 else cv2.INTER_AREA)

    for i, img in enumerate(frames(src, a.start, dur, W, H)):
        if i >= n_out:
            break
        frame = np.vstack([fit(img, cam_win, (ow, top_h)), fit(img, game_win, (ow, bot_h))])
        if a.divider:
            frame[top_h - a.divider // 2: top_h + (a.divider + 1) // 2] = 0
        p.stdin.write(frame.tobytes())
        if a.debug and i == n_out // 2:
            d = img.copy()
            bx, by, bw, bh = (int(v) for v in cam["box"])
            cv2.rectangle(d, (bx, by), (bx + bw, by + bh), (0, 220, 255), 4)
            for (wx, wy, ww, wh), col in ((cam_win, (255, 200, 0)), (game_win, (60, 255, 60))):
                cv2.rectangle(d, (wx, wy), (wx + ww, wy + wh), col, 3)
            cv2.circle(d, (int(fx), int(fy)), int(fh / 2), (0, 220, 255), 2)
            dbg = out.with_name(out.stem + "_debug.png")
            cv2.imwrite(str(dbg), cv2.resize(d, (1280, int(1280 * H / W))))
            print(f"debug -> {dbg}")
    p.stdin.close(); p.wait()
    print(f"done -> {out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", type=Path)
    ap.add_argument("-o", "--out", type=Path)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--dur", type=float, default=None)
    ap.add_argument("--aspect", default="9:16")
    ap.add_argument("--size", default="1080x1920", help="output WxH")
    ap.add_argument("--zoom", type=float, default=1.0, help=">1 crops tighter than full height")
    ap.add_argument("--eye-line", type=float, default=0.4, help="face height in the crop, from the top (with --zoom > 1)")
    ap.add_argument("--deadzone", type=float, default=0.12, help="share of the crop width the face may drift before the frame moves")
    ap.add_argument("--follow", type=float, default=5.0, help="follow speed (spring omega, 1/s): higher = snappier")
    ap.add_argument("--analyze-fps", type=float, default=6)
    ap.add_argument("--det-width", type=int, default=960, help="detection image width")
    ap.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    ap.add_argument("--debug", action="store_true")
    ap.add_argument("--path-only", action="store_true")
    sp = ap.add_argument_group("split layout (streams with a facecam)")
    sp.add_argument("--layout", choices=["follow", "split"], default="follow")
    sp.add_argument("--cam", help="facecam box x,y,w,h in source pixels (skips auto-detect)")
    sp.add_argument("--split", type=float, default=0.4, help="share of the height for the facecam on top")
    sp.add_argument("--game-x", type=float, default=0.5, help="gameplay crop centre, 0 = left .. 1 = right")
    sp.add_argument("--game-zoom", type=float, default=1.0, help=">1 crops the gameplay tighter")
    sp.add_argument("--cam-inset", type=float, default=0.02, help="trim this share off each side of the cam box (border)")
    sp.add_argument("--divider", type=int, default=0, help="black line between the halves, px")
    a = ap.parse_args()

    src = a.video.resolve()
    W, H, fps, total = probe(src)
    dur = min(a.dur or total - a.start, total - a.start)
    out = (a.out or src.with_name(src.stem + "_vertical.mp4")).resolve()
    ow, oh = (int(v) for v in a.size.lower().split("x"))
    if a.layout == "split":
        print(f"{src.name}: {W}x{H} @ {fps:.2f} fps, {dur:.1f} s -> split {ow}x{oh}")
        return split_layout(a, src, W, H, fps, dur, out, ow, oh)
    an, ad = (float(v) for v in a.aspect.split(":"))
    ch = H / max(a.zoom, 1.0); cw = ch * an / ad
    if cw > W:                                       # source narrower than the target aspect: full width instead
        cw = W; ch = W * ad / an
    print(f"{src.name}: {W}x{H} @ {fps:.2f} fps, {dur:.1f} s -> crop {cw:.0f}x{ch:.0f} -> {ow}x{oh}")

    track, dname = analyse(src, a.start, dur, W, H, a.analyze_fps, min(a.det_width, W), a.model)
    found = sum(s["x"] is not None for s in track)
    print(f"detector {dname}: face in {found}/{len(track)} samples ({100 * found / max(1, len(track)):.0f} %), "
          f"{sum(s['cut'] for s in track)} cuts")
    n_out = int(round(dur * fps))
    path = camera_path(track, n_out, fps, W, H, cw, ch, a.deadzone, a.follow, a.eye_line)
    pj = out.with_suffix(".path.json")
    pj.write_text(json.dumps({"source": str(src), "start": a.start, "dur": dur, "fps": fps, "crop": [cw, ch],
                              "detector": dname, "track": track, "path": [[round(x, 1), round(y, 1)] for x, y in path]}))
    print(f"path -> {pj}")
    if a.path_only:
        return

    enc = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{ow}x{oh}", "-r", f"{fps}", "-i", "-"]
    if has_audio(src):
        enc += ["-ss", str(a.start), "-t", str(dur), "-i", str(src), "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k"]
    enc += ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-shortest", str(out)]
    p = subprocess.Popen(enc, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    dbg = None
    if a.debug:
        dw, dh = 960, int(round(960 * H / W / 2) * 2)
        dbg_out = out.with_name(out.stem + "_debug.mp4")
        dbg = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{dw}x{dh}",
                                "-r", f"{fps}", "-i", "-", "-c:v", "libx264", "-crf", "23", "-pix_fmt", "yuv420p", str(dbg_out)],
                               stdin=subprocess.PIPE)
        ts = np.array([s["t"] for s in track])
    for i, img in enumerate(frames(src, a.start, dur, W, H)):
        if i >= len(path):
            break
        cx, cy = path[i]
        x0 = int(round(cx - cw / 2)); y0 = int(round(cy - ch / 2))
        x0 = min(max(x0, 0), W - int(cw)); y0 = min(max(y0, 0), H - int(ch))
        crop = img[y0:y0 + int(ch), x0:x0 + int(cw)]
        try:
            p.stdin.write(cv2.resize(crop, (ow, oh), interpolation=cv2.INTER_LANCZOS4 if ow > cw else cv2.INTER_AREA).tobytes())
        except (BrokenPipeError, OSError) as exc:
            raise RuntimeError("FFmpeg encoder stopped while receiving reframed frames") from exc
        if dbg:
            k = dw / W
            d = cv2.resize(img, (dw, dh), interpolation=cv2.INTER_AREA)
            s = track[int(np.argmin(np.abs(ts - i / fps)))] if len(ts) else None
            if s and s["x"] is not None:
                cv2.circle(d, (int(s["x"] * k), int(s["y"] * k)), max(4, int(s["fh"] * k / 2)), (0, 220, 255), 2)
            cv2.rectangle(d, (int(x0 * k), int(y0 * k)), (int((x0 + cw) * k), int((y0 + ch) * k)), (60, 255, 60), 2)
            dbg.stdin.write(d.tobytes())
    p.stdin.close()
    stderr = p.stderr.read().decode("utf-8", errors="replace") if p.stderr else ""
    code = p.wait()
    if code:
        raise RuntimeError(f"FFmpeg encode failed (exit {code}): {stderr[-2000:]}")
    if not out.is_file() or out.stat().st_size == 0:
        raise RuntimeError(f"FFmpeg did not create a non-empty output: {out}")
    if dbg:
        dbg.stdin.close()
        dbg_code = dbg.wait()
        if dbg_code:
            raise RuntimeError(f"FFmpeg debug encode failed (exit {dbg_code})")
        print(f"debug -> {dbg_out}")
    print(f"done -> {out}")


if __name__ == "__main__":
    sys.exit(main())
