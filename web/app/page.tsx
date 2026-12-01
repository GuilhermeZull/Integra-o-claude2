"use client";

import { useCallback, useEffect, useState } from "react";

type Presets = { camera: string[]; vfx: string[]; styles: string[]; aspect_video: string[]; aspect_image: string[] };
type Job = { id: string; kind: "image" | "video"; status: string; prompt: string; output: string | null; error: string | null; mode?: string; camera?: string | null };
type Template = { id: string; category: string; title: string; prompt: string };
type Character = { id: string; name: string; description: string; image: string | null };

const label = (s: string) => s.replace(/_/g, " ");

export default function Home() {
  const [presets, setPresets] = useState<Presets | null>(null);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [chars, setChars] = useState<Character[]>([]);
  const [tab, setTab] = useState<"video" | "image" | "motion" | "chars">("video");

  const [prompt, setPrompt] = useState("");
  const [aspect, setAspect] = useState("16:9");
  const [seconds, setSeconds] = useState(4);
  const [camera, setCamera] = useState("");
  const [style, setStyle] = useState("");
  const [vfx, setVfx] = useState<string[]>([]);
  const [charId, setCharId] = useState("");
  const [seed, setSeed] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const [cName, setCName] = useState("");
  const [cDesc, setCDesc] = useState("");
  const [cFile, setCFile] = useState<File | null>(null);

  const [templates, setTemplates] = useState<Template[]>([]);
  const [templateId, setTemplateId] = useState("");
  const [control, setControl] = useState("pose");
  const [motionVideo, setMotionVideo] = useState<File | null>(null);
  const [motionImages, setMotionImages] = useState<File[]>([]);

  const refreshJobs = useCallback(async () => {
    try { setJobs(await (await fetch("/api/jobs")).json()); } catch {}
  }, []);
  const refreshChars = useCallback(async () => {
    try { setChars(await (await fetch("/api/characters")).json()); } catch {}
  }, []);

  useEffect(() => {
    fetch("/api/presets").then((r) => r.json()).then(setPresets).catch(() => setError("Backend offline em :8000"));
    fetch("/api/motion-templates").then((r) => r.json()).then(setTemplates).catch(() => {});
    refreshJobs(); refreshChars();
    const t = setInterval(refreshJobs, 3000);
    return () => clearInterval(t);
  }, [refreshJobs, refreshChars]);

  useEffect(() => { setAspect(tab === "image" ? "1:1" : "16:9"); }, [tab]);

  async function submit() {
    setBusy(true); setError("");
    const fd = new FormData();
    fd.set("prompt", prompt);
    fd.set("aspect", aspect);
    if (style) fd.set("style", style);
    if (charId) fd.set("character_id", charId);
    if (seed) fd.set("seed", seed);
    if (tab === "motion") {
      fd.set("seconds", String(seconds));
      fd.set("control", control);
      if (motionVideo) fd.set("video", motionVideo);
      motionImages.forEach((f) => fd.append("images", f));
    }
    if (tab === "video") {
      fd.set("seconds", String(seconds));
      if (camera) fd.set("camera", camera);
      fd.set("vfx", vfx.join(","));
      if (file) fd.set("image", file);
    }
    const res = await fetch(`/api/generate/${tab}`, { method: "POST", body: fd });
    if (!res.ok) setError((await res.json().catch(() => ({}))).detail || "Erro ao enviar");
    await refreshJobs();
    setBusy(false);
  }

  async function addChar() {
    const fd = new FormData();
    fd.set("name", cName); fd.set("description", cDesc);
    if (cFile) fd.set("image", cFile);
    await fetch("/api/characters", { method: "POST", body: fd });
    setCName(""); setCDesc(""); setCFile(null);
    refreshChars();
  }

  const toggleVfx = (v: string) => setVfx((cur) => (cur.includes(v) ? cur.filter((x) => x !== v) : [...cur, v]));

  return (
    <div className="wrap">
      <div className="card">
        <h1>Higgs <span>Free</span></h1>
        <div className="tabs">
          {(["video", "image", "motion", "chars"] as const).map((t) => (
            <button key={t} className={`tab ${tab === t ? "on" : ""}`} onClick={() => setTab(t)}>
              {t === "video" ? "Vídeo" : t === "image" ? "Imagem" : t === "motion" ? "Motion" : "Personagens"}
            </button>
          ))}
        </div>

        {tab === "chars" ? (
          <>
            <label>Nome</label>
            <input type="text" value={cName} onChange={(e) => setCName(e.target.value)} />
            <label>Descrição (entra no prompt)</label>
            <textarea value={cDesc} onChange={(e) => setCDesc(e.target.value)} placeholder="woman, 30s, short red hair, green jacket" />
            <label>Imagem de referência (1º frame dos vídeos)</label>
            <input type="file" accept="image/*" onChange={(e) => setCFile(e.target.files?.[0] ?? null)} />
            <button className="go" disabled={!cName} onClick={addChar}>Salvar personagem</button>
            <div style={{ marginTop: 16 }}>
              {chars.map((c) => (
                <div key={c.id} className="small" style={{ display: "flex", justifyContent: "space-between", padding: "4px 0" }}>
                  <span>{c.name}</span>
                  <a href="#" onClick={async (e) => { e.preventDefault(); await fetch(`/api/characters/${c.id}`, { method: "DELETE" }); refreshChars(); }}>remover</a>
                </div>
              ))}
            </div>
          </>
        ) : (
          <>
            <label>Prompt</label>
            <textarea value={prompt} onChange={(e) => setPrompt(e.target.value)} placeholder="A runner on a mountain ridge at sunrise" />

            <div className="row">
              <div>
                <label>Proporção</label>
                <select value={aspect} onChange={(e) => setAspect(e.target.value)}>
                  {(tab === "image" ? presets?.aspect_image : presets?.aspect_video)?.map((a) => <option key={a}>{a}</option>)}
                </select>
              </div>
              <div>
                <label>Estilo</label>
                <select value={style} onChange={(e) => setStyle(e.target.value)}>
                  <option value="">—</option>
                  {presets?.styles.map((s) => <option key={s} value={s}>{label(s)}</option>)}
                </select>
              </div>
            </div>

            <label>Personagem</label>
            <select value={charId} onChange={(e) => setCharId(e.target.value)}>
              <option value="">—</option>
              {chars.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>

            {tab === "video" && (
              <>
                <label>Câmera</label>
                <select value={camera} onChange={(e) => setCamera(e.target.value)}>
                  <option value="">—</option>
                  {presets?.camera.map((c) => <option key={c} value={c}>{label(c)}</option>)}
                </select>

                <label>VFX</label>
                <div className="chips">
                  {presets?.vfx.map((v) => (
                    <button key={v} className={`chip ${vfx.includes(v) ? "on" : ""}`} onClick={() => toggleVfx(v)}>{label(v)}</button>
                  ))}
                </div>

                <div className="row">
                  <div>
                    <label>Duração (s)</label>
                    <input type="number" min={1} max={6.5} step={0.5} value={seconds} onChange={(e) => setSeconds(Number(e.target.value))} />
                  </div>
                  <div>
                    <label>Seed</label>
                    <input type="text" value={seed} onChange={(e) => setSeed(e.target.value.replace(/\D/g, ""))} placeholder="aleatória" />
                  </div>
                </div>

                <label>Imagem inicial (opcional, vira imagem→vídeo)</label>
                <input type="file" accept="image/*" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
              </>
            )}

            {tab === "motion" && (
              <>
                <label>Template</label>
                <select
                  value={templateId}
                  onChange={(e) => {
                    setTemplateId(e.target.value);
                    const t = templates.find((x) => x.id === e.target.value);
                    if (t) setPrompt(t.prompt);
                  }}
                >
                  <option value="">—</option>
                  {templates.map((t) => <option key={t.id} value={t.id}>{t.category} · {t.title}</option>)}
                </select>
                <p className="small">Use @Video1 para o movimento e @Image1, @Image2… para os personagens.</p>

                <label>Vídeo com o movimento (até 100 MB)</label>
                <input type="file" accept="video/*" onChange={(e) => setMotionVideo(e.target.files?.[0] ?? null)} />
                <label>Imagens dos personagens (1 a 3)</label>
                <input type="file" accept="image/*" multiple onChange={(e) => setMotionImages(Array.from(e.target.files ?? []).slice(0, 3))} />

                <div className="row">
                  <div>
                    <label>Controle</label>
                    <select value={control} onChange={(e) => setControl(e.target.value)}>
                      <option value="pose">pose (recomendado)</option>
                      <option value="edges">bordas</option>
                    </select>
                  </div>
                  <div>
                    <label>Duração (s)</label>
                    <input type="number" min={1} max={5} step={0.5} value={seconds} onChange={(e) => setSeconds(Number(e.target.value))} />
                  </div>
                </div>
                <p className="small">Envie apenas vídeos e imagens que você tem direito de usar.</p>
              </>
            )}

            {error && <p className="err">{error}</p>}
            <button className="go" disabled={busy || !prompt || (tab === "motion" && (!motionVideo || motionImages.length === 0))} onClick={submit}>{busy ? "Enviando…" : "Gerar"}</button>
          </>
        )}
      </div>

      <div>
        <div className="grid">
          {jobs.map((j) => (
            <div key={j.id} className="job">
              {j.status === "done" && j.output ? (
                j.kind === "video" ? <video src={j.output} controls loop muted playsInline /> : <img src={j.output} alt={j.prompt} />
              ) : (
                <div className="ph">{j.status === "failed" ? <span className="err">falhou</span> : j.status === "running" ? "gerando…" : "na fila"}</div>
              )}
              <div className="meta">
                {j.prompt.slice(0, 90)}
                {j.error && <div className="err">{j.error}</div>}
                <div><a href="#" onClick={async (e) => { e.preventDefault(); await fetch(`/api/jobs/${j.id}`, { method: "DELETE" }); refreshJobs(); }}>apagar</a></div>
              </div>
            </div>
          ))}
        </div>
        {jobs.length === 0 && <p className="small">Nenhuma geração ainda.</p>}
      </div>
    </div>
  );
}
