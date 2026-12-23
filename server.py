from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import yt_dlp, os, uuid

app = Flask(__name__)
CORS(app)
os.makedirs("downloads", exist_ok=True)

@app.route("/")
def home():
    return "Server is running"

@app.route("/info", methods=["POST"])
def info():
    url = request.json.get("url","").strip()
    if not url: return jsonify(error="no url"),400
    try:
        with yt_dlp.YoutubeDL({"quiet":True,"noplaylist":True}) as y:
            d = y.extract_info(url, download=False)
        return jsonify(title=d.get("title"), thumb=d.get("thumbnail"), duration=d.get("duration"), site=d.get("extractor_key"))
    except Exception as e:
        return jsonify(error=str(e)),400

@app.route("/download", methods=["POST"])
def download():
    url = request.json.get("url","").strip()
    quality = request.json.get("quality","720")
    name = str(uuid.uuid4())[:8]
    fmt = "bestaudio/best" if quality=="mp3" else f"best[height<={quality}]/best"
    opts = {"quiet":True,"noplaylist":True,"format":fmt,"outtmpl":f"downloads/{name}.%(ext)s"}
    if quality=="mp3":
        opts["postprocessors"]=[{"key":"FFmpegExtractAudio","preferredcodec":"mp3"}]
    try:
        with yt_dlp.YoutubeDL(opts) as y:
            d = y.extract_info(url, download=True)
            path = y.prepare_filename(d)
            if quality=="mp3": path = os.path.splitext(path)[0]+".mp3"
        return send_file(path, as_attachment=True)
    except Exception as e:
        return jsonify(error=str(e)),400

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT",5000)))
