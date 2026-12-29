"""
Draw-a-box zoom: drag a box over a frame, and the video smoothly punches in on that box, holds,
then eases back out. Free and local (ffmpeg only).

1) Pick the box (opens a page in your browser with the frame; drag a box, then copy the line it shows):
    py -3.12 tools/zoom_box.py pick "Done/clip.mp4" --at 12.5

2) Apply one or more zooms (start,end,x,y,w,h in seconds and source pixels):
    py -3.12 tools/zoom_box.py apply "Done/clip.mp4" --zoom 12.5,15,300,500,400,700 --zoom 20,22,0,0,540,960
    options: --ease 0.35 (seconds to zoom in/out)  --max 3 (max zoom)  --out path

Claude can also choose the box itself by looking at a frame (zoom_box.py frame clip.mp4 --at 12.5).
"""
import argparse
import base64
import json
import subprocess
import sys
import webbrowser
from pathlib import Path


def probe(path: Path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height:format=duration", "-of", "json", str(path)],
                         check=True, capture_output=True, text=True).stdout
    d = json.loads(out)
    return d["streams"][0]["width"], d["streams"][0]["height"], float(d["format"]["duration"])


def grab_frame(src: Path, at: float, dst: Path):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(at), "-i", str(src),
                    "-frames:v", "1", str(dst)], check=True)


PAGE = """<!doctype html><meta charset=utf-8><title>Draw a zoom box</title>
<style>body{background:#111;color:#eee;font:15px system-ui;margin:16px}
#w{position:relative;display:inline-block;cursor:crosshair;user-select:none}
#w img{max-height:80vh;display:block}#b{position:absolute;border:2px solid #ff3b3b;background:#ff3b3b22;display:none}
code{background:#222;padding:6px 10px;display:block;margin:8px 0;white-space:pre-wrap}
input{width:70px;background:#222;color:#eee;border:1px solid #444;padding:3px}</style>
<p>Drag a box over what to zoom into. Zoom from <input id=s value="__AT__"> s to <input id=e value="__END__"> s</p>
<div id=w><img id=i src="data:image/png;base64,__IMG__"><div id=b></div></div>
<p>Then run this (it is copied for you when you let go):</p><code id=c>(draw a box)</code>
<script>
const W=__W__,H=__H__,img=document.getElementById('i'),b=document.getElementById('b'),c=document.getElementById('c');
let p=null,box=null;
function xy(ev){const r=img.getBoundingClientRect();return[Math.max(0,Math.min(r.width,ev.clientX-r.left)),Math.max(0,Math.min(r.height,ev.clientY-r.top)),r]}
img.parentElement.onmousedown=ev=>{ev.preventDefault();p=xy(ev)};
onmousemove=ev=>{if(!p)return;const[x,y]=xy(ev);const l=Math.min(x,p[0]),t=Math.min(y,p[1]);
 Object.assign(b.style,{display:'block',left:l+'px',top:t+'px',width:Math.abs(x-p[0])+'px',height:Math.abs(y-p[1])+'px'});
 const k=W/p[2].width;box=[l*k,t*k,Math.abs(x-p[0])*k,Math.abs(y-p[1])*k].map(Math.round)};
function line(){if(!box)return;const s=document.getElementById('s').value,e=document.getElementById('e').value;
 c.textContent='py -3.12 tools/zoom_box.py apply "__SRC__" --zoom '+[s,e,...box].join(',');
 navigator.clipboard&&navigator.clipboard.writeText(c.textContent).catch(()=>{})}
onmouseup=()=>{if(p){p=null;line()}};document.querySelectorAll('input').forEach(i=>i.oninput=line);
</script>"""


def cmd_pick(args):
    w, h, dur = probe(args.video)
    png = args.video.with_name(args.video.stem + f"_zoompick_{args.at:.1f}.png")
    grab_frame(args.video, args.at, png)
    html = (PAGE.replace("__IMG__", base64.b64encode(png.read_bytes()).decode())
            .replace("__W__", str(w)).replace("__H__", str(h))
            .replace("__AT__", f"{args.at:.2f}").replace("__END__", f"{min(dur, args.at + 2.5):.2f}")
            .replace("__SRC__", str(args.video).replace("\\", "/")))
    page = png.with_suffix(".html")
    page.write_text(html, encoding="utf-8")
    png.unlink()
    print(f"Opened {page}\nDrag a box, then run the line it shows.")
    webbrowser.open(page.resolve().as_uri())


def cmd_frame(args):
    dst = args.out or args.video.with_name(args.video.stem + f"_frame_{args.at:.1f}.png")
    grab_frame(args.video, args.at, dst)
    w, h, _ = probe(args.video)
    print(f"{dst}  ({w}x{h}; box coords are in these pixels)")


def progress_expr(zooms, ease):
    """0 outside every zoom, smoothstep up to 1 over `ease` s, hold, smoothstep back down."""
    parts = []
    for z in zooms:
        s, e = z["start"], z["end"]
        e_in = min(ease, (e - s) / 2)
        up = f"(T-{s})/{e_in}"
        dn = f"({e}-T)/{e_in}"
        lin = f"clip(min({up},{dn}),0,1)"
        parts.append(f"between(T,{s},{e})*{lin}*{lin}*(3-2*{lin})")
    return "+".join(parts) if parts else "0"


def cmd_apply(args):
    w, h, dur = probe(args.video)
    zooms = []
    for z in args.zoom:
        s, e, x, y, bw, bh = [float(v) for v in z.split(",")]
        if e <= s or bw <= 0 or bh <= 0:
            sys.exit(f"bad --zoom {z}: need start<end and a box with width and height")
        k = min(args.max, w / bw, h / bh)  # fit the box, never past --max
        zooms.append({"start": s, "end": e, "k": max(1.0, k),
                      "cx": x + bw / 2, "cy": y + bh / 2})
    zooms.sort(key=lambda z: z["start"])
    for a, b in zip(zooms, zooms[1:]):
        if b["start"] < a["end"]:
            sys.exit("zooms overlap in time; give each its own range")

    p = progress_expr(zooms, args.ease)
    # each zoom has its own strength and centre; outside it, P=0 so the frame is untouched
    zexpr = "1+" + "+".join(f"between(T,{z['start']},{z['end']})*({z['k'] - 1:.4f})" for z in zooms)
    cx = f"{w / 2}+" + "+".join(f"between(T,{z['start']},{z['end']})*({z['cx'] - w / 2:.1f})" for z in zooms)
    cy = f"{h / 2}+" + "+".join(f"between(T,{z['start']},{z['end']})*({z['cy'] - h / 2:.1f})" for z in zooms)
    P = f"({p})"
    Z = f"(1+({zexpr}-1)*{P})"
    CX = f"({w / 2}+(({cx})-{w / 2})*{P})"
    CY = f"({h / 2}+(({cy})-{h / 2})*{P})"

    def tv(e, var):  # scale names time 't', crop also 't'
        return e.replace("T", var)

    # scale up by Z each frame, then crop a W x H window centred on the moving centre
    vf = (f"scale=w='2*trunc({w}*{tv(Z, 't')}/2)':h='2*trunc({h}*{tv(Z, 't')}/2)':eval=frame:flags=lanczos,"
          f"crop=w={w}:h={h}:x='clip({tv(CX, 't')}*iw/{w}-{w}/2,0,iw-{w})':"
          f"y='clip({tv(CY, 't')}*ih/{h}-{h}/2,0,ih-{h})',setsar=1")
    out = args.out or args.video.with_name(args.video.stem + "_zoom.mp4")
    print(f"{len(zooms)} zoom(s): " + ", ".join(f"{z['start']}-{z['end']}s x{z['k']:.2f}" for z in zooms))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-stats", "-i", str(args.video), "-vf", vf,
                    "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                    "-c:a", "copy", str(out)], check=True)
    print(f"Done -> {out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("pick"); a.add_argument("video", type=Path); a.add_argument("--at", type=float, default=0)
    a.set_defaults(fn=cmd_pick)
    f = sub.add_parser("frame"); f.add_argument("video", type=Path); f.add_argument("--at", type=float, default=0)
    f.add_argument("--out", type=Path); f.set_defaults(fn=cmd_frame)
    b = sub.add_parser("apply"); b.add_argument("video", type=Path)
    b.add_argument("--zoom", action="append", required=True, help="start,end,x,y,w,h")
    b.add_argument("--ease", type=float, default=0.35); b.add_argument("--max", type=float, default=3.0)
    b.add_argument("--out", type=Path); b.set_defaults(fn=cmd_apply)
    args = ap.parse_args()
    if not args.video.exists():
        sys.exit(f"not found: {args.video}")
    args.fn(args)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as e:
        sys.exit(f"ffmpeg failed ({e.returncode})")
