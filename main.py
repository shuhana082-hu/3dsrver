"""ছবি থেকে 3D: Render-এ চলা ওয়েব সার্ভার। AI-এর কাজ হয় Hugging Face Space-এ।"""
import io, os, random, shutil, tempfile, threading, time, uuid, hmac
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, PlainTextResponse
from gradio_client import Client, handle_file
from PIL import Image, ImageOps

BASE = Path(__file__).parent
OUT = Path(tempfile.gettempdir()) / "models"
OUT.mkdir(exist_ok=True)

SPACE = os.getenv("SPACE_ID", "microsoft/TRELLIS.2")
TOKEN = os.getenv("HF_TOKEN") or None
CODE = os.getenv("ACCESS_CODE", "")

jobs, lock = {}, threading.Lock()
pool = ThreadPoolExecutor(max_workers=1)  # একবারে একটা মডেল
app = FastAPI()


@app.api_route("/ping", methods=["GET", "HEAD"])  # UptimeRobot এখানে আসবে
def ping():
    return PlainTextResponse("ok")


@app.get("/")
def home():
    return FileResponse(BASE / "index.html")


@app.get("/app.js")
def script():
    return FileResponse(BASE / "app.js", media_type="text/javascript")


def run(job_id, image_path, quality):
    job = jobs[job_id]
    try:
        job.update(state="running", step="AI সার্ভারে সংযোগ হচ্ছে")
        client = Client(SPACE, token=TOKEN, verbose=False)
        api = client.view_api(return_format="dict", print_info=False)["named_endpoints"]
        print("AI endpoints:", {k: [p.get("parameter_name") for p in v["parameters"]] for k, v in api.items()}, flush=True)

        def call(name, **values):
            # AI পেজ যে ঘরগুলো চায় শুধু সেগুলোই পাঠানো হয়, বাকিগুলো তার নিজের ডিফল্ট
            if name not in api:
                raise RuntimeError(f"AI পেজে {name} নেই। আছে: {', '.join(api)}")
            wanted = [p.get("parameter_name") for p in api[name]["parameters"]]
            return client.predict(api_name=name, **{k: v for k, v in values.items() if k in wanted})

        if "/start_session" in api:
            call("/start_session")
        job["step"] = "ছবির পেছনের অংশ সরানো হচ্ছে"
        clean = handle_file(image_path)
        if "/preprocess_image" in api:
            out = call("/preprocess_image", image=clean, input=clean)
            clean = handle_file(out["path"] if isinstance(out, dict) else out)
        job["step"] = "3D আকৃতি তৈরি হচ্ছে (লাইনে অপেক্ষা হতে পারে)"
        res, faces, tex = ("512", 100000, 1024) if quality == "fast" else ("1024", 300000, 2048)
        call("/image_to_3d", image=clean, seed=random.randint(0, 2**31 - 1), resolution=res,
             ss_guidance_strength=7.5, ss_guidance_rescale=0.7, ss_sampling_steps=12, ss_rescale_t=5.0,
             shape_slat_guidance_strength=7.5, shape_slat_guidance_rescale=0.5,
             shape_slat_sampling_steps=12, shape_slat_rescale_t=3.0,
             tex_slat_guidance_strength=1.0, tex_slat_guidance_rescale=0.0,
             tex_slat_sampling_steps=12, tex_slat_rescale_t=3.0)
        job["step"] = "রং বসিয়ে GLB ফাইল বানানো হচ্ছে"
        result = call("/extract_glb", decimation_target=faces, texture_size=tex)
        glb = result[-1]
        glb = glb["path"] if isinstance(glb, dict) else glb
        shutil.copy(glb, OUT / f"{job_id}.glb")
        job.update(state="done", step="তৈরি হয়েছে")
    except Exception as e:
        print("job failed:", repr(e), flush=True)
        text = str(e)
        if "quota" in text.lower():
            text = "আজকের ফ্রি GPU সময় শেষ। কাল আবার চেষ্টা করুন।\n" + text
        job.update(state="error", step=text[:400] or "AI সার্ভার কাজটি করতে পারেনি। পরে আবার চেষ্টা করুন।")
    finally:
        Path(image_path).unlink(missing_ok=True)


def cleanup():
    old = time.time() - 6 * 3600
    for key, job in list(jobs.items()):
        if job["time"] < old and job["state"] in ("done", "error"):
            (OUT / f"{key}.glb").unlink(missing_ok=True)
            jobs.pop(key, None)


@app.post("/api/generate")
def generate(image: UploadFile = File(...), quality: str = Form("fast"), code: str = Form("")):
    if CODE and not hmac.compare_digest(code.encode(), CODE.encode()):
        raise HTTPException(403, "গোপন কোড ভুল")
    data = image.file.read(8 * 1024 * 1024 + 1)
    if len(data) > 8 * 1024 * 1024:
        raise HTTPException(413, "ছবি ৮ MB-এর কম হতে হবে")
    try:
        picture = Image.open(io.BytesIO(data))
        if picture.width * picture.height > 30_000_000:
            raise ValueError
        picture = ImageOps.exif_transpose(picture).convert("RGBA")
        picture.thumbnail((1536, 1536))
    except Exception:
        raise HTTPException(400, "এটা ঠিকঠাক ছবি নয়")
    with lock:
        cleanup()
        if sum(j["state"] in ("queued", "running") for j in jobs.values()) >= 3:
            raise HTTPException(429, "সার্ভার ব্যস্ত, একটু পরে চেষ্টা করুন")
        job_id = uuid.uuid4().hex
        path = OUT / f"{job_id}.png"
        picture.save(path)
        jobs[job_id] = {"state": "queued", "step": "লাইনে আছে", "time": time.time()}
    pool.submit(run, job_id, str(path), quality)
    return {"id": job_id}


@app.get("/api/job/{job_id}")
def status(job_id: str):
    if job_id not in jobs:
        raise HTTPException(404, "কাজটি পাওয়া যায়নি (সার্ভার আবার চালু হয়ে থাকতে পারে)")
    return jobs[job_id]


@app.get("/api/model/{job_id}")
def model(job_id: str):
    if jobs.get(job_id, {}).get("state") != "done":
        raise HTTPException(404, "মডেল নেই")
    return FileResponse(OUT / f"{job_id}.glb", media_type="model/gltf-binary", filename="character.glb")
