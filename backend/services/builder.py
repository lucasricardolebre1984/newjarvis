import os, json, time, re, io, zipfile

QUESTIONS = [
  ("nome", "Qual será o NOME do assistente?"),
  ("segmento", "Qual o segmento?"),
  ("canais", "Quais canais? (lista)"),
  ("tom", "Qual o tom de voz?"),
  ("tarefas", "Liste tarefas principais."),
  ("dados", "Quais dados pode acessar? (lista)"),
  ("regras", "Regras de ouro."),
  ("faq", "Cole FAQs e respostas."),
  ("integ", "Integrações (lista)."),
  ("kpis", "KPIs (lista).")
]

def _norm_list(s): return [x.strip() for x in re.split(r"[,;/\n]", s) if x.strip()]

class BotBuilder:
    def __init__(self, sid):
        from .memory import Memory
        self.sid = f"builder:{sid}"
        self.mem = Memory()

    def _get(self):
        raw = self.mem.get(self.sid)
        return json.loads(raw) if raw else {"created": int(time.time()), "answers":{}, "step":0}

    def _set(self, obj): 
        self.mem.set(self.sid, json.dumps(obj))

    def start(self, seed=None):
        st = self._get()
        if seed: st["answers"].update(seed)
        st["step"] = 0
        self._set(st)
        k,q = QUESTIONS[0]
        return {"ok":True,"next":{"field":k,"question":q},"progress":"0/%d"%len(QUESTIONS)}

    def ingest(self, text):
        st = self._get()
        step = st.get("step",0)
        if step >= len(QUESTIONS): 
            return {"ok":True,"done":True}

        field, _ = QUESTIONS[step]
        ans = (text or "").strip()

        if field in ("canais","tarefas","dados","integ","kpis"):
            ans = _norm_list(ans)

        st["answers"][field] = ans
        st["step"] = step+1
        self._set(st)

        if st["step"] >= len(QUESTIONS): 
            return {"ok":True,"done":True}

        k,q = QUESTIONS[st["step"]]
        return {"ok":True,"next":{"field":k,"question":q},"progress":"%d/%d"%(st["step"],len(QUESTIONS))}

    def state(self): 
        st = self._get()
        return {"ok":True,"step":st["step"],"answers":st["answers"]}

    def build_bundle(self):
        a = self._get()["answers"]

        nome     = a.get("nome","Assistant")
        segmento = a.get("segmento","geral")
        canais   = a.get("canais",[])
        tom      = a.get("tom","profissional e humano")
        tarefas  = a.get("tarefas",[])
        dados    = a.get("dados",[])
        regras   = a.get("regras","")
        faq      = a.get("faq","")
        integ    = a.get("integ",[])
        kpis     = a.get("kpis",[])

        prompt = (
            f"Você é {nome} ({segmento}). "
            f"Tom: {tom}. "
            f"Tarefas: {', '.join(tarefas)}. "
            f"Acessos: {', '.join(dados)}. "
            f"Regras: {regras}. "
            f"FAQ: {faq}."
        )

        flows = {
            "channels": canais,
            "actions": {
                "saudar":{"say":"Oi! Como posso te ajudar?"},
                "consultar_pedido":{"webhook":"POST /webhook/pedido_status"},
                "criar_agendamento":{"webhook":"POST /webhook/agendar"},
                "gerar_orcamento":{"webhook":"POST /webhook/orcamento"},
                "transferir_humano":{"say":"Te conecto com um atendente agora."}
            }
        }

        openapi = {
            "openapi":"3.0.0",
            "info":{"title": f"{nome} Webhooks","version":"1.0.0"},
            "paths":{
                "/webhook/pedido_status":{
                    "post":{"summary":"Consulta status pedido","responses":{"200":{"description":"OK"}}}
                },
                "/webhook/agendar":{
                    "post":{"summary":"Cria agendamento","responses":{"200":{"description":"OK"}}}
                },
                "/webhook/orcamento":{
                    "post":{"summary":"Gera orçamento","responses":{"200":{"description":"OK"}}}
                }
            }
        }

        checklist = {
            "webchat":[ "Embed no site", "Definir sessão", "Ações HTTP -> backend" ],
            "whatsapp":[ "Configurar Cloud API/WABA", "Webhook inbound", "Templates" ],
            "telegram":[ "Criar bot", "Webhook inbound", "Envio" ]
        }

        return {
            "name": nome,
            "segment": segmento,
            "channels": canais,
            "system_prompt": prompt,
            "flows": flows,
            "openapi": openapi,
            "checklist": {c: checklist.get(c,[]) for c in (canais or ["webchat"])},
            "integrations": integ,
            "kpis": kpis,
            "created_at": int(time.time())
        }

    def export(self):
        return {"ok":True,"bundle": self.build_bundle()}

    def export_zip(self, sid):
        b = self.build_bundle()

        def dict_to_yaml(d, indent=0):
            y=""
            sp="  "*indent
            if isinstance(d, dict):
                for k,v in d.items():
                    if isinstance(v,(dict,list)):
                        y+=f"{sp}{k}:\n{dict_to_yaml(v,indent+1)}"
                    else:
                        y+=f"{sp}{k}: {v}\n"
            elif isinstance(d,list):
                for it in d:
                    if isinstance(it,(dict,list)):
                        y+=f"{sp}-\n{dict_to_yaml(it,indent+1)}"
                    else:
                        y+=f"{sp}- {it}\n"
            return y

        flows_json = json.dumps(b["flows"], ensure_ascii=False, indent=2)
        openapi_yaml = dict_to_yaml(b["openapi"])

        checklist_md = (
            "# Checklist por Canal\n\n" +
            "\n".join([
                f"## {c}\n" + "\n".join([f"- [ ] {it}" for it in items]) + "\n"
                for c,items in b["checklist"].items()
            ])
        )

        mem = io.BytesIO()
        with zipfile.ZipFile(mem, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("prompt.txt", b["system_prompt"])
            z.writestr("flows.json", flows_json)
            z.writestr("openapi.yaml", openapi_yaml)
            z.writestr("checklist.md", checklist_md)
            z.writestr("bundle.json", json.dumps(b, ensure_ascii=False, indent=2))

        mem.seek(0)
        return mem.read()
