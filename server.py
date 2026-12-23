from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import yt_dlp, os, uuid

app = Flask(__name__)
CORS(app)
os.makedirs("downloads", exist_ok=True)

BASE = {
    "quiet": True,
    "noplaylist": True,
}

def is_facebook(url):
    return "facebook.com" in url or "fb.watch" in url

@app.route("/")
def home():
    return "Facebook downloader server is running"

@app.route("/info", methods=["POST"])
def info():
    url = request.json.get("url", "").strip()
    if not url:
        return jsonify(error="no url"), 400
    if not is_facebook(url):
        return jsonify(error="facebook only"), 400
    try:
        with yt_dlp.YoutubeDL(BASE) as y:
            d = y.extract_info(url, download=False)
        stream = d.get("url")
        if not stream:
            fmts = [f for f in d.get("formats", []) if f.get("url") and f.get("vcodec") not in (None, "none")]
            if fmts:
                stream = fmts[-1]["url"]
        return jsonify(
            title=d.get("title"),
            thumb=d.get("thumbnail"),
            duration=d.get("duration"),
            stream=stream,
        )
    except Exception as e:
        return jsonify(error=str(e)), 400

def do_download(url, quality):
    name = str(uuid.uuid4())[:8]
    opts = dict(BASE)
    opts["outtmpl"] = f"downloads/{name}.%(ext)s"
    if quality.startswith("mp3"):
        opts["format"] = "bestaudio[ext=m4a]/bestaudio/best"
    else:
        opts["format"] = f"best[height<={quality}][ext=mp4]/best[height<={quality}]/best"
    with yt_dlp.YoutubeDL(opts) as y:
        d = y.extract_info(url, download=True)
        path = y.prepare_filename(d)
    if not os.path.exists(path):
        for ext in [".m4a", ".mp4", ".webm", ".mp3"]:
            p = os.path.splitext(path)[0] + ext
            if os.path.exists(p):
                path = p
                break
    return path, d.get("title", "facebook-video")

@app.route("/download", methods=["POST"])
def download():
    url = request.json.get("url", "").strip()
    quality = str(request.json.get("quality", "720"))
    if not is_facebook(url):
        return jsonify(error="facebook only"), 400
    try:
        path, title = do_download(url, quality)
        return send_file(path, as_attachment=True)
    except Exception as e:
        return jsonify(error=str(e)), 400

@app.route("/file")
def file():
    url = request.args.get("url", "").strip()
    quality = request.args.get("quality", "720")
    if not is_facebook(url):
        return jsonify(error="facebook only"), 400
    try:
        path, title = do_download(url, quality)
        ext = ".mp3" if quality.startswith("mp3") else ".mp4"
        safe = "".join(c for c in title if c not in '\\/:*?"<>|')[:60] or "facebook-video"
        return send_file(path, as_attachment=True, download_name=safe + ext)
    except Exception as e:
        return jsonify(error=str(e)), 400

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
