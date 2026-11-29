
import os
import json
import mimetypes
from pathlib import Path
from urllib.parse import unquote
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

VIDEO_DIR = Path("/tmp/kino_cover_videos")
VIDEO_DIR.mkdir(exist_ok=True)
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

PAGE = r"""
<!DOCTYPE html>
<html lang="uz">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Xusan Kino Cover TV</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#090914;color:white;font-family:Arial}
header{text-align:center;background:#171329;padding:22px}
h1{color:#e5c4ff;margin:0}
main{max-width:900px;margin:auto;padding:14px}
.screen{background:black;border:3px solid #9255d0;border-radius:15px;overflow:hidden}
video{width:100%;display:block;aspect-ratio:16/9}
h2{text-align:center;color:#e5c4ff}
.panel{background:#171329;border-radius:12px;padding:15px;margin-top:18px}
button{background:#7840bd;color:white;border:0;border-radius:9px;padding:12px;margin:5px}
input{max-width:100%;margin:8px 0}
#status{text-align:center;color:#bbb}
</style>
</head>
<body>
<header>
<h1>📺 XUSAN KINO COVER TV</h1>
<p>KINO • TREYLER • MUSIQA</p>
</header>
<main>
<div class="screen">
<video id="tv" controls playsinline autoplay muted></video>
</div>
<h2 id="title">Xush kelibsiz!</h2>
<p id="status">TV efiri tayyorlanmoqda...</p>
<div class="panel">
<h3>🎬 Administrator paneli</h3>
<input id="password" type="password" placeholder="Administrator paroli">
<br>
<input id="files" type="file" accept="video/*" multiple>
<br>
<button onclick="uploadVideos()">Videolarni serverga yuklash</button>
<p id="uploadStatus"></p>
</div>
<div class="panel">
<h3>📺 Efir ro‘yxati</h3>
<div id="playlist">Yuklanmoqda...</div>
</div>
</main>
<script>
const tv=document.getElementById("tv");
let videos=[], index=0;

async function refresh(){
 const r=await fetch("/playlist");
 videos=await r.json();
 document.getElementById("playlist").innerHTML=
 videos.length ? videos.map(v=>"<p>"+v+"</p>").join("") : "Hozircha video yo‘q";
 if(videos.length && !tv.src) play(0);
}
function play(i){
 if(!videos.length)return;
 index=(i+videos.length)%videos.length;
 tv.src="/media/"+encodeURIComponent(videos[index]);
 document.getElementById("title").textContent=videos[index];
 document.getElementById("status").textContent="Xusan Kino Cover TV — efirda";
 tv.play().catch(()=> {
 document.getElementById("status").textContent=
 "Videoni boshlash uchun ekranni bosing";
 });
}
tv.onended=()=>play(index+1);

async function uploadVideos(){
 const files=document.getElementById("files").files;
 const password=document.getElementById("password").value;
 const status=document.getElementById("uploadStatus");
 if(!files.length){status.textContent="Avval video tanlang";return;}
 for(const file of files){
  status.textContent="Yuklanmoqda: "+file.name;
  const r=await fetch("/upload/"+encodeURIComponent(file.name),{
   method:"POST",headers:{"X-Password":password},
   body:file
  });
  const result=await r.text();
  if(!r.ok){status.textContent=result;return;}
 }
 status.textContent="Videolar yuklandi!";
 document.getElementById("files").value="";
 await refresh();
}
refresh();
setInterval(refresh,30000);
</script>
</body>
</html>
"""

class Handler(BaseHTTPRequestHandler):
    def send_text(self, code, message, content_type="text/plain; charset=utf-8"):
        data = message.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            return self.send_text(200, PAGE, "text/html; charset=utf-8")

        if self.path == "/playlist":
            names = sorted(
                [p.name for p in VIDEO_DIR.iterdir()
                 if p.is_file() and p.suffix.lower() in
                 (".mp4", ".mov", ".m4v", ".webm")],
                key=lambda n: (VIDEO_DIR / n).stat().st_mtime
            )
            return self.send_text(200, json.dumps(names))

        if self.path.startswith("/media/"):
            name = Path(unquote(self.path[len("/media/"):])).name
            file = VIDEO_DIR / name
            if not file.is_file():
                return self.send_text(404, "Video topilmadi")
            size = file.stat().st_size
            mime = mimetypes.guess_type(name)[0] or "video/mp4"
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(size))
            self.send_header("Accept-Ranges", "bytes")
            self.end_headers()
            with file.open("rb") as f:
                while chunk := f.read(1024 * 1024):
                    self.wfile.write(chunk)
            return

        self.send_text(404, "Topilmadi")

    def do_POST(self):
        if not self.path.startswith("/upload/"):
            return self.send_text(404, "Topilmadi")
        if not ADMIN_PASSWORD:
            return self.send_text(503, "Render’da ADMIN_PASSWORD sozlanmagan")
        if self.headers.get("X-Password", "") != ADMIN_PASSWORD:
            return self.send_text(403, "Parol noto‘g‘ri")

        name = Path(unquote(self.path[len("/upload/"):])).name
        if Path(name).suffix.lower() not in (".mp4", ".mov", ".m4v", ".webm"):
            return self.send_text(400, "Faqat video fayl yuklang")

        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > 500 * 1024 * 1024:
            return self.send_text(413, "Video 500 MB dan kichik bo‘lishi kerak")

        safe_name = name.replace("/", "_").replace("\\", "_")
        target = VIDEO_DIR / safe_name
        with target.open("wb") as f:
            remaining = length
            while remaining:
                chunk = self.rfile.read(min(1024 * 1024, remaining))
                if not chunk:
                    break
                f.write(chunk)
                remaining -= len(chunk)

        if remaining:
            target.unlink(missing_ok=True)
            return self.send_text(400, "Yuklash tugamadi")
        self.send_text(200, "Yuklandi: " + safe_name)

    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()

port = int(os.environ.get("PORT", 10000))
ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
