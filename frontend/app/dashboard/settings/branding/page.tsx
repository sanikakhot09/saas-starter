"use client";

import Image from "next/image";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Check, Eye, Palette, Pencil, Save, Trash2 } from "lucide-react";
import { useState } from "react";
import { apiRequest } from "@/lib/api/client";
import type { Branding } from "@/lib/branding";
import { assetUrl } from "@/lib/assets";
import { useTheme } from "@/providers/theme-provider";

const builtInThemes = ["corporate", "emerald", "synthwave", "cyberpunk", "dracula", "nord"];

export default function BrandingPage() {
  const queryClient = useQueryClient();
  const { branding: currentBranding, setBranding, applyTheme } = useTheme();
  const [values, setValues] = useState<Branding>(currentBranding);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const save = useMutation({
    mutationFn: () => apiRequest<Branding>("/settings/branding", {
      method: "PUT", body: JSON.stringify(values),
    }),
    onSuccess: (saved) => {
      setValues(saved);
      setBranding(saved);
      setMessage("Your brand settings are live across the workspace.");
      setError("");
      void queryClient.invalidateQueries({ queryKey: ["branding"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard-overview"] });
    },
    onError: (cause: Error) => setError(cause.message),
  });

  async function uploadAsset(kind: "logo" | "favicon", file?: File) {
    if (!file) return;
    const formData = new FormData();
    formData.set("file", file);
    try {
      const result = await apiRequest<Record<string, string>>(`/settings/${kind}`, { method: "POST", body: formData });
      const key = kind === "logo" ? "app_logo" : "app_favicon";
      const next = { ...values, [key]: result[key] };
      setValues(next);
      setBranding(next);
      setMessage(`${kind === "logo" ? "Logo" : "Favicon"} uploaded.`);
      setError("");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "The image could not be uploaded.");
    }
  }

  async function deleteAsset(kind: "logo" | "favicon") {
    const key = kind === "logo" ? "app_logo" : "app_favicon";
    if (!values[key]) return;
    try {
      const result = await apiRequest<Record<string, string | null>>(`/settings/${kind}`, { method: "DELETE" });
      const next = { ...values, [key]: result[key] };
      setValues(next);
      setBranding(next);
      setMessage(`${kind === "logo" ? "Logo" : "Favicon"} deleted.`);
      setError("");
      void queryClient.invalidateQueries({ queryKey: ["branding"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard-overview"] });
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "The image could not be deleted.");
    }
  }

  function chooseTheme(theme: string) {
    setValues({ ...values, active_theme: theme });
    applyTheme(theme, values.custom_palettes);
  }

  function updatePalette(index: number, field: "name" | "primary" | "secondary" | "accent", value: string) {
    const custom_palettes = values.custom_palettes.map((palette, paletteIndex) =>
      paletteIndex === index ? { ...palette, [field]: value } : palette,
    );
    setValues({ ...values, custom_palettes });
    applyTheme(values.active_theme, custom_palettes);
  }

  return <div className="mx-auto max-w-5xl space-y-7">
    <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end"><div><p className="text-sm text-base-content/50">Workspace administration</p><h1 className="mt-1 text-3xl font-semibold">Brand & appearance</h1><p className="mt-2 text-sm text-base-content/55">Shape the experience your team sees across the whole workspace.</p></div><button className="btn btn-primary btn-sm" onClick={() => save.mutate()} disabled={save.isPending}><Save size={16} />{save.isPending ? "Saving…" : "Save changes"}</button></div>
    {message && <div role="status" className="alert alert-success text-sm"><Check size={17} />{message}</div>}
    {error && <div role="alert" className="alert alert-error text-sm">{error}</div>}
    <section className="rounded-2xl border border-base-300 bg-base-100 p-6">
      <div className="mb-6 flex items-start gap-3"><span className="grid size-10 place-items-center rounded-xl bg-primary/10 text-primary"><Palette size={19} /></span><div><h2 className="font-semibold">Workspace identity</h2><p className="mt-1 text-sm text-base-content/55">These details appear on sign-in, in the dashboard, and in browser metadata.</p></div></div>
      <div className="grid gap-5 md:grid-cols-2">
        <label className="form-control min-w-0"><span className="label-text font-medium">Application name</span><input className="input input-bordered w-full" maxLength={100} value={values.app_name} onChange={(event) => setValues({ ...values, app_name: event.target.value })} /></label>
        <label className="form-control min-w-0"><span className="label-text font-medium">Tagline</span><input className="input input-bordered w-full" maxLength={200} value={values.app_tagline} onChange={(event) => setValues({ ...values, app_tagline: event.target.value })} /></label>
        <label className="form-control min-w-0 md:col-span-2"><span className="label-text font-medium">Footer text</span><input className="input input-bordered w-full" maxLength={300} value={values.footer_text} onChange={(event) => setValues({ ...values, footer_text: event.target.value })} /></label>
      </div>
      <div className="mt-6 grid gap-4 sm:grid-cols-2">
        {(["logo", "favicon"] as const).map((kind) => <div key={kind} className="rounded-xl border border-base-200 p-4"><div className="flex items-center justify-between"><div><p className="text-sm font-medium">{kind === "logo" ? "Primary logo" : "Browser favicon"}</p><p className="mt-1 text-xs text-base-content/50">PNG, JPEG, WebP or ICO · max 5 MB</p></div><div className="flex gap-1"><label className="btn btn-ghost btn-sm" title={kind === "logo" ? "Replace logo" : "Replace favicon"}><Pencil size={15} />{kind === "logo" ? (values.app_logo ? "Edit" : "Upload") : (values.app_favicon ? "Edit" : "Upload")}<input type="file" accept="image/png,image/jpeg,image/webp,image/x-icon" className="sr-only" onChange={(event) => { void uploadAsset(kind, event.target.files?.[0]); event.target.value = ""; }} /></label><button type="button" className="btn btn-ghost btn-sm text-error" title={`Delete ${kind}`} aria-label={`Delete ${kind}`} disabled={!(kind === "logo" ? values.app_logo : values.app_favicon)} onClick={() => void deleteAsset(kind)}><Trash2 size={15} />Delete</button></div></div>
          <div className="mt-4 flex min-h-16 items-center gap-3 rounded-lg bg-base-200/50 p-3">{assetUrl(kind === "logo" ? values.app_logo : values.app_favicon) ? <Image unoptimized src={assetUrl(kind === "logo" ? values.app_logo : values.app_favicon)!} width={kind === "logo" ? 140 : 36} height={36} alt={`${kind} preview`} className="max-h-9 w-auto object-contain" /> : <span className="text-xs text-base-content/45">No {kind} uploaded — using the default mark</span>}<span className="ml-auto flex items-center gap-1 text-[10px] text-base-content/40"><Eye size={12} />Preview</span></div>
        </div>)}
      </div>
    </section>
    <section className="rounded-2xl border border-base-300 bg-base-100 p-6">
      <div className="mb-5"><h2 className="font-semibold">Choose a workspace palette</h2><p className="mt-1 text-sm text-base-content/55">Select a built-in theme or customize one of your brand palettes. Click a swatch to preview immediately.</p></div>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">{builtInThemes.map((theme) => <button key={theme} onClick={() => chooseTheme(theme)} className={`flex items-center justify-between rounded-xl border p-4 text-left transition ${values.active_theme === theme ? "border-primary bg-primary/5 ring-1 ring-primary" : "border-base-300 hover:border-primary/40"}`}><span><span className="block font-medium capitalize">{theme}</span><span className="mt-1 block text-xs text-base-content/50">Built-in DaisyUI theme</span></span><span className="flex gap-1"><i className="size-4 rounded-full bg-primary" /><i className="size-4 rounded-full bg-secondary" /><i className="size-4 rounded-full bg-accent" /></span></button>)}</div>
      <div className="mt-7 grid gap-4 lg:grid-cols-3">{values.custom_palettes.map((palette, index) => <div key={`palette-${index}`} className={`rounded-xl border p-4 ${values.active_theme === `custom-${index + 1}` ? "border-primary bg-primary/5 ring-1 ring-primary" : "border-base-300"}`}><button className="flex w-full items-center justify-between text-left" onClick={() => chooseTheme(`custom-${index + 1}`)}><span className="font-medium">Custom palette {index + 1}</span><span className="flex gap-1">{[palette.primary, palette.secondary, palette.accent].map((color) => <i key={color} className="size-4 rounded-full border border-black/10" style={{ backgroundColor: color }} />)}</span></button><input aria-label={`Palette ${index + 1} name`} className="input input-bordered input-sm mt-4 w-full" value={palette.name} onChange={(event) => updatePalette(index, "name", event.target.value)} />{(["primary", "secondary", "accent"] as const).map((field) => <label key={field} className="mt-3 flex items-center justify-between text-xs capitalize text-base-content/60">{field}<span className="flex items-center gap-2"><input type="color" value={palette[field]} onChange={(event) => updatePalette(index, field, event.target.value)} className="size-8 cursor-pointer rounded border-0 bg-transparent" /><code>{palette[field]}</code></span></label>)}</div>)}</div>
    </section>
    <section className="rounded-2xl border border-base-300 bg-base-100 p-6">
      <h2 className="font-semibold">Workspace policies</h2><p className="mt-1 text-sm text-base-content/55">Manage account creation and verification requirements.</p>
      <div className="mt-5 divide-y divide-base-200"><label className="flex items-center justify-between gap-4 py-4"><span><span className="block text-sm font-medium">Allow self-registration</span><span className="mt-1 block text-xs text-base-content/50">Let people create their own member account.</span></span><input type="checkbox" className="toggle toggle-primary" checked={values.allow_registration} onChange={(event) => setValues({ ...values, allow_registration: event.target.checked })} /></label><p className="py-4 text-xs text-base-content/50">Email verification is required for every self-registered account before sign-in.</p></div>
    </section>
  </div>;
}
