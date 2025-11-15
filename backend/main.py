import os, json
from fastapi import FastAPI, Header, Body, Response, Depends
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from .services.builder import BotBuilder
from .services.sentinel import run_quick_scan

APP_NAME = os.getenv("APP_NAME","Automania Jarvis")
API_KEY = os.getenv("JARVIS_API_KEY","")
origins = os.getenv("ALLOW_ORIGINS","*").split(",")

app = FastAPI(title=APP_NAME)
app.add_middleware(CORSMiddleware,
    allow_origins=origins, allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"])

def auth(authorization: str | None = Header(None)):
    if not API_KEY: return True
    if not authorization or not authorization.lower().startswith("bearer "):
        return JSONResponse({"ok":False,"error":"unauthorized"}, status_code=401)
    token = authorization.split(" ",1)[1].strip()
    if token != API_KEY: return JSONResponse({"ok":False,"error":"forbidden"}, status_code=403)
    return True

@app.get("/health")
def health(): return {"ok": True, "app": APP_NAME, "env": {"port": os.getenv("PORT","8765")}}

@app.get("/sentinela/quick", dependencies=[Depends(auth)])
def sentinela_quick(): return run_quick_scan()

@app.post("/builder/start", dependencies=[Depends(auth)])
def builder_start(x_session: str | None = Header(None), seed: dict | None = Body(None)):
    b = BotBuilder(x_session or "default"); return b.start(seed)

@app.post("/builder/ingest", dependencies=[Depends(auth)])
def builder_ingest(x_session: str | None = Header(None), text: str = Body(..., embed=True)):
    b = BotBuilder(x_session or "default"); return b.ingest(text)

@app.get("/builder/state", dependencies=[Depends(auth)])
def builder_state(x_session: str | None = Header(None)):
    b = BotBuilder(x_session or "default"); return b.state()

@app.get("/builder/export", dependencies=[Depends(auth)])
def builder_export(x_session: str | None = Header(None)):
    sid = x_session or "default"; b = BotBuilder(sid)
    out = b.export()
    os.makedirs("reports", exist_ok=True)
    fn = f"reports/builder-{sid}.json"
    with open(fn,"w",encoding="utf-8") as f: json.dump(out["bundle"], f, ensure_ascii=False, indent=2)
    return {"ok": True, "file": fn, **out}

@app.get("/builder/export/zip", dependencies=[Depends(auth)])
def builder_export_zip(x_session: str | None = Header(None)):
    sid = x_session or "default"; b = BotBuilder(sid)
    blob = b.export_zip(sid)
    os.makedirs("reports", exist_ok=True)
    with open(f"reports/builder-{sid}.zip","wb") as f: f.write(blob)
    return Response(content=blob, media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="builder-{sid}.zip"'})

@app.get("/config/openwebui/presets", dependencies=[Depends(auth)])
def openwebui_presets():
    return {
      "creator": {
        "name": "Criador de Chatbots (Automania)",
        "system_prompt": "Você é a Jarvis Criadora de Chatbots da Automania AI...",
        "actions": [
          {"name":"Iniciar Criador","method":"POST","url":"http://backend:8765/builder/start","headers":[{"Authorization":"Bearer "},{"X-Session":""}],"body":"{}"},
          {"name":"Enviar Mensagem ao Criador","method":"POST","url":"http://backend:8765/builder/ingest","headers":[{"Authorization":"Bearer "},{"X-Session":""}],"body":"{\"text\":\"\"}"}
        ]
      },
      "sentinela": {
        "name": "Módulo Sentinela (Automania)",
        "system_prompt": "Quando o usuário disser 'ativar módulo sentinela', dispare a ação HTTP /sentinela/quick e reporte o resumo.",
        "actions": [
          {"name":"Sentinela Quick","method":"GET","url":"http://backend:8765/sentinela/quick","headers":[{"Authorization":"Bearer "}]}
        ]
      }
    }
