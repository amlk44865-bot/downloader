from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import yt_dlp, os, uuid

app = Flask(__name__)
CORS(app)
os.makedirs("downloads", exist_ok=True)

BASE = {
    "quiet": True,
    "noplaylist": True,
    "extractor_args": {"youtube": {"player_client": ["android", "web"]}},
}

@app.route("/")
def home():
    return "Server is running"

@app.route("/info", methods=["POST"])
def info():
    url = request.json.get("url","").strip()
    if not url: return jsonify(error="no url"),400
    try:
        with yt_dlp.YoutubeDL(BASE) as y:
            d = y.extract_info(url, download=False)
        return jsonify(title=d.get("title"), thumb=d.get("thumbnail"), duration=d.get("duration"), site=d.get("extractor_key"))
    except Exception as e:
        return jsonify(error=str(e)),400

@app.route("/search", methods=["POST"])
def search():
    q = request.json.get("q","").strip()
    if not q: return jsonify(error="no query"),400
    try:
        with yt_dlp.YoutubeDL({"quiet":True,"extract_flat":True}) as y:
            d = y.extract_info("ytsearch15:"+q, download=False)
        out=[]
        for e in d.get("entries",[]):
            if e: out.append({"title":e.get("title"),"url":"https://www.youtube.com/watch?v="+e.get("id",""),"thumb":(e.get("thumbnails") or [{}])[-1].get("url"),"duration":e.get("duration"),"channel":e.get("channel") or e.get("uploader")})
        return jsonify(results=out)
    except Exception as e:
        return jsonify(error=str(e)),400

@app.route("/download", methods=["POST"])
def download():
    url = request.json.get("url","").strip()
    quality = str(request.json.get("quality","720"))
    name = str(uuid.uuid4())[:8]
    opts = dict(BASE)
    opts["outtmpl"] = f"downloads/{name}.%(ext)s"
    if quality.startswith("mp3"):
        bitrate = quality.split("_")[1] if "_" in quality else "128"
        opts["format"] = "bestaudio/best"
        opts["postprocessors"] = [{"key":"FFmpegExtractAudio","preferredcodec":"mp3","preferredquality":bitrate}]
    else:
        opts["format"] = f"best[height<={quality}][ext=mp4]/best[height<={quality}]/best"
        opts["merge_output_format"] = "mp4"
    try:
        with yt_dlp.YoutubeDL(opts) as y:
            d = y.extract_info(url, download=True)
            path = y.prepare_filename(d)
            if quality.startswith("mp3"):
                path = os.path.splitext(path)[0]+".mp3"
            elif not os.path.exists(path):
                path = os.path.splitext(path)[0]+".mp4"
        return send_file(path, as_attachment=True)
    except Exception as e:
        return jsonify(error=str(e)),400

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT",5000)))
