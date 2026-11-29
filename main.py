
from http.server import BaseHTTPRequestHandler, HTTPServer
from html import escape
import os

HTML = """
<!DOCTYPE html>
<html lang="uz">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Xusan Kino Cover TV</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#090914;color:white;font-family:Arial,sans-serif}
header{text-align:center;padding:22px 10px;background:#171329}
header h1{margin:0;color:#e5c4ff;font-size:25px}
header p{color:#aaa;margin:8px 0 0}
main{max-width:850px;margin:20px auto;padding:12px}
.screen{background:#000;border:3px solid #8e55ce;border-radius:16px;overflow:hidden}
video{width:100%;display:block;aspect-ratio:16/9;background:#000}
.now{text-align:center;padding:15px}
.now h2{color:#d8aaff;margin:5px}
.controls{display:flex;justify-content:center;gap:12px;flex-wrap:wrap}
button{background:#783fc0;color:white;border:0;padding:13px 20px;
border-radius:10px;font-size:16px}
.note{text-align:center;color:#aaa;font-size:13px;margin:22px}
</style>
</head>
<body>
<header>
<h1>📺 XUSAN KINO COVER TV</h1>
<p>KINO • TREYLER • MUSIQA</p>
</header>
<main>
<div class="screen">
<video id="tv" controls playsinline></video>
</div>
<div class="now">
<h2 id="status">XUSH KELIBSIZ!</h2>
<p>Bizning kino va musiqa telekanalimiz</p>
</div>
<div class="controls">
<button onclick="document.getElementById('files').click()">🎬 Video tanlash</button>
<button onclick="playNext()">⏭ Keyingisi</button>
<button onclick="document.getElementById('tv').requestFullscreen()">⛶ To‘liq ekran</button>
<input id="files" type="file" accept="video/*" multiple hidden>
</div>
<p class="note">Xusan Kino Cover — sizning kino olamingiz</p>
</main>
<script>
const tv=document.getElementById('tv');
const files=document.getElementById('files');
let videos=[], index=0;
files.onchange=()=>{
 videos=Array.from(files.files);
 index=0;
 playNext();
};
function playNext(){
 if(!videos.length)return;
 tv.src=URL.createObjectURL(videos[index]);
 document.getElementById('status').textContent=
 videos[index].name;
 tv.play().catch(()=>{});
}
tv.onended=()=>{
 index=(index+1)%videos.length;
 playNext();
};
</script>
</body>
</html>
"""

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(HTML.encode("utf-8"))

port = int(os.environ.get("PORT", 10000))
HTTPServer(("0.0.0.0", port), Handler).serve_forever()
