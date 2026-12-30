/** One-click Groq setup: the address, type and key setting are fixed, so staff choose only the model. The key itself stays in the server settings. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Check, Minus, Zap } from "lucide-react";
import { useState } from "react";
import { Button, failed, Field, Note, Panel, Select } from "./ui";
import { api } from "../lib/api";
import { useApp } from "../lib/app";

const MODELS: [string, string][] = [["openai/gpt-oss-120b", "GPT-OSS 120B (best answers)"], ["openai/gpt-oss-20b", "GPT-OSS 20B (faster)"], ["qwen/qwen3.8-27b", "Qwen 3.8 27B (alternative)"]];
export function QuickGroq() {
  const { t } = useApp(); const qc = useQueryClient(); const [model, setModel] = useState(MODELS[0][0]); const [use, setUse] = useState("all");
  const go = useMutation({ mutationFn: async () => { const r: any = await api("/ai/providers/quick/groq", { body: { model, use_for: use, make_default: true } }); if (!r.key_present) return r; const h: any = await api(`/ai/providers/${r.id}/test`, { body: {} }).catch((e: any) => ({ ok: false, error: String(e?.message ?? e) })); return { ...r, health: h }; }, onError: failed, onSettled: () => { qc.invalidateQueries({ queryKey: ["providers"] }); qc.invalidateQueries({ queryKey: ["ai", "tasks"] }); } });
  const r = go.data as any;
  return (
    <Panel title="Connect Groq" sub="Free to try. Three steps.">
      <ol className="stack g8 small" style={{ margin: 0, paddingLeft: 18, listStyleType: "decimal" }}>
        <li>{t("Create a free key at console.groq.com.")}</li>
        <li>{t("Put it in the server settings (Render, Environment) as GROQ_API_KEY. Never type it here or send it in a message.")}</li>
        <li>{t("Choose the model below and press Connect. The address and type are filled in for you.")}</li>
      </ol>
      <div className="row wrap" style={{ marginTop: 12 }}>
        <Field label="Model"><Select value={model} opts={MODELS} onChange={(e) => setModel(e.target.value)} /></Field>
        <Field label="Use it for"><Select value={use} opts={[["all", "Every AI job that can use it"], ["newsletter", "Newsletter drafts only"]]} onChange={(e) => setUse(e.target.value)} /></Field>
        <div style={{ alignSelf: "end" }}><Button kind="primary" icon={Zap} busy={go.isPending} onClick={() => go.mutate()}>{t("Connect Groq")}</Button></div>
      </div>
      {r && <div className="stack g4 small" style={{ marginTop: 12 }}>
        <p className="row">{r.key_present ? <Check size={14} aria-hidden="true" /> : <Minus size={14} aria-hidden="true" />}{t(r.key_present ? "Connected. The key was found on the server. Press Test in the list below." : "Saved, but GROQ_API_KEY was not found on the server yet. Add it and restart the service.")}</p>
        {r.health && <p className="row">{r.health.ok ? <Check size={14} aria-hidden="true" /> : <Minus size={14} aria-hidden="true" />}{r.health.ok ? t("The test call to Groq worked.") : t("The test call failed: {x}", { x: String(r.health.error ?? "").slice(0, 160) })}</p>}
        <p className="sec">{t("Chosen for: {x}", { x: r.assigned.join(", ") })}</p></div>}
      <Note tone="warn">{t("Text sent to an outside provider leaves this server. In test or live mode the hospital's safety limits still apply, so patient chat answers stay restricted. Use synthetic data only while testing.")}</Note>
    </Panel>
  );
}
