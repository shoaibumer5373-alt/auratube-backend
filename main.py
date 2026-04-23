from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
import yt_dlp
import os
import uuid

app = FastAPI()
DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

@app.get("/")
def read_root():
    return {"status": "Auratube Backend Active"}

@app.get("/extract")
def extract_info(url: str):
    if not url:
        raise HTTPException(status_code=400, detail="URL is required")
    
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            
            formats = []
            for f in info.get("formats", []):
                if f.get("filesize") or f.get("filesize_approx"):
                    formats.append({
                        "id": f.get("format_id"),
                        "ext": f.get("ext"),
                        "quality": f.get("format_note") or f.get("resolution"),
                        "size": f.get("filesize") or f.get("filesize_approx"),
                        "vcodec": f.get("vcodec"),
                        "acodec": f.get("acodec"),
                    })
            
            return {
                "title": info.get("title"),
                "thumbnail": info.get("thumbnail"),
                "duration": info.get("duration"),
                "uploader": info.get("uploader"),
                "url": url,
                "formats": formats
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/download")
def download_media(url: str, format_id: str, background_tasks: BackgroundTasks):
    # This endpoint starts the download/processing on the server
    # and returns a unique ID to poll or a direct link if already done
    file_id = str(uuid.uuid4())
    output_path = os.path.join(DOWNLOAD_DIR, f"{file_id}.%(ext)s")
    
    ydl_opts = {
        'format': f"{format_id}+bestaudio/best" if format_id != "mp3" else "bestaudio/best",
        'outtmpl': output_path,
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }] if format_id == "mp3" else [],
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
            
            # Find the actual file (extension might change due to post-processing)
            files = [f for f in os.listdir(DOWNLOAD_DIR) if f.startswith(file_id)]
            if not files:
                raise Exception("File processing failed")
            
            return FileResponse(
                path=os.path.join(DOWNLOAD_DIR, files[0]),
                filename=f"auratube_{files[0]}"
            )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
