"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Camera, Check, LoaderCircle, Trash2, UploadCloud } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { UserAvatar } from "@/components/common/user-avatar";
import { apiRequest, type User } from "@/lib/api/client";
import { useAuth } from "@/providers/auth-provider";
import { useTheme } from "@/providers/theme-provider";

const profileSchema = z.object({
  full_name: z.string().trim().min(2).max(120),
  email: z.email(),
});
const passwordSchema = z.object({
  current_password: z.string().min(1),
  new_password: z.string().min(8).max(128),
});

export default function ProfilePage() {
  const { user, setUser } = useAuth();
  const { branding, mode, setMode } = useTheme();
  const client = useQueryClient();
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [passwordMessage, setPasswordMessage] = useState("");
  const [passwordError, setPasswordError] = useState("");
  const [showAvatarActions, setShowAvatarActions] = useState(false);
  const [avatarBusy, setAvatarBusy] = useState(false);
  const avatarContainerRef = useRef<HTMLDivElement>(null);
  const avatarInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!showAvatarActions) return;
    function handleOutsidePointerDown(event: PointerEvent) {
      if (avatarContainerRef.current && !avatarContainerRef.current.contains(event.target as Node)) {
        setShowAvatarActions(false);
      }
    }
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") setShowAvatarActions(false);
    }
    document.addEventListener("pointerdown", handleOutsidePointerDown);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("pointerdown", handleOutsidePointerDown);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [showAvatarActions]);
  const { data } = useQuery({
    queryKey: ["profile"],
    queryFn: () => apiRequest<{ user: User; theme_mode: string }>("/users/me"),
  });
  const profileForm = useForm({ resolver: zodResolver(profileSchema), values: {
    full_name: data?.user.full_name ?? user?.full_name ?? "",
    email: data?.user.email ?? user?.email ?? "",
  } });
  const passwordForm = useForm({ resolver: zodResolver(passwordSchema) });
  const saveProfile = useMutation({
    mutationFn: (values: z.infer<typeof profileSchema>) => apiRequest<{ user: User }>("/users/me", {
      method: "PUT", body: JSON.stringify(values),
    }),
    onSuccess: ({ user: updated }) => {
      setUser({ ...updated, role: user?.role ?? updated.role });
      setMessage("Your profile has been saved.");
      setError("");
      void client.invalidateQueries({ queryKey: ["profile"] });
    },
    onError: (cause: Error) => setError(cause.message),
  });
  const savePassword = useMutation({
    mutationFn: (values: z.infer<typeof passwordSchema>) => apiRequest("/users/me/password", {
      method: "PUT", body: JSON.stringify(values),
    }),
    onSuccess: () => {
      passwordForm.reset();
      setPasswordMessage("Password changed successfully.");
      setPasswordError("");
    },
    onError: (cause: Error) => {
      setPasswordError(cause.message);
      setPasswordMessage("");
    },
  });

  async function uploadAvatar(file?: File) {
    if (!file) return;
    setAvatarBusy(true);
    setError("");
    const formData = new FormData();
    formData.set("file", file);
    try {
      const response = await apiRequest<{ avatar_url: string }>("/users/me/avatar", { method: "POST", body: formData });
      if (user) setUser({ ...user, avatar_url: response.avatar_url });
      setMessage("Your photo has been updated.");
      setShowAvatarActions(false);
      void client.invalidateQueries({ queryKey: ["profile"] });
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Upload failed");
    } finally {
      setAvatarBusy(false);
    }
  }

  async function deleteAvatar() {
    if (!user?.avatar_url) return;
    setAvatarBusy(true);
    setError("");
    try {
      await apiRequest<{ avatar_url: null }>("/users/me/avatar", { method: "DELETE" });
      setUser({ ...user, avatar_url: null });
      setMessage("Your photo has been removed.");
      setShowAvatarActions(false);
      void client.invalidateQueries({ queryKey: ["profile"] });
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not remove photo");
    } finally {
      setAvatarBusy(false);
    }
  }

  async function updateTheme(theme_mode: string) {
    try {
      await apiRequest("/users/me/theme", { method: "PUT", body: JSON.stringify({ theme_mode }) });
      if (theme_mode === "light" || theme_mode === "dark" || theme_mode === "system") setMode(theme_mode);
      setMessage("Your theme preference has been saved.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not save your preference");
    }
  }

  return <div className="mx-auto max-w-4xl space-y-7">
    <div><p className="text-sm text-base-content/50">Your account</p><h1 className="mt-1 text-3xl font-semibold">Profile & preferences</h1><p className="mt-2 text-sm text-base-content/55">Manage the personal details and security settings for your account.</p></div>
    {message && <div role="status" className="alert alert-success text-sm"><Check size={17} />{message}</div>}
    {error && <div role="alert" className="alert alert-error text-sm">{error}</div>}
    <section className="rounded-2xl border border-base-300 bg-base-100 p-6">
      <div className="mb-6"><h2 className="font-semibold">Personal details</h2><p className="mt-1 text-sm text-base-content/55">Your name and email are used across your workspace.</p></div>
      <div className="mb-6 flex items-center gap-4">
        <div
          ref={avatarContainerRef}
          onMouseEnter={() => setShowAvatarActions(true)}
          onClick={() => setShowAvatarActions(true)}
          className="relative inline-flex size-16 shrink-0 cursor-pointer items-center justify-center rounded-full"
        >
          <UserAvatar
            fullName={user?.full_name}
            email={user?.email}
            avatarUrl={user?.avatar_url}
            size="lg"
            alt="Your profile"
          />
          {showAvatarActions && (
            <div className="absolute inset-0 flex items-center justify-center gap-1.5 rounded-full bg-slate-950/65 backdrop-blur-[1px]">
              <button
                type="button"
                aria-label="Change profile photo"
                title="Change profile photo"
                disabled={avatarBusy}
                onClick={(event) => {
                  event.stopPropagation();
                  avatarInputRef.current?.click();
                }}
                className="flex size-6 items-center justify-center rounded-full bg-white text-slate-900 shadow transition hover:scale-105 disabled:opacity-50"
              >
                <Camera size={13} />
              </button>
              <button
                type="button"
                aria-label="Delete profile photo"
                title={user?.avatar_url ? "Delete profile photo" : "No profile photo to delete"}
                disabled={!user?.avatar_url || avatarBusy}
                onClick={(event) => {
                  event.stopPropagation();
                  void deleteAvatar();
                }}
                className="flex size-6 items-center justify-center rounded-full bg-error text-error-content shadow transition hover:scale-105 disabled:cursor-not-allowed disabled:opacity-40"
              >
                <Trash2 size={13} />
              </button>
            </div>
          )}
          <input
            ref={avatarInputRef}
            type="file"
            accept="image/png,image/jpeg,image/webp"
            className="sr-only"
            onChange={(event) => {
              const file = event.target.files?.[0];
              event.target.value = "";
              void uploadAvatar(file);
            }}
          />
        </div>
        <div>
          <p className="font-medium">{user?.full_name}</p>
          <p className="text-sm text-base-content/50">{user?.email}</p>
          <button
            type="button"
            disabled={avatarBusy}
            onClick={() => avatarInputRef.current?.click()}
            className="btn btn-ghost btn-xs mt-2 gap-2"
          >
            <UploadCloud size={14} />Update photo
          </button>
        </div>
      </div>
      <form className="grid min-w-0 gap-5 sm:grid-cols-2" onSubmit={profileForm.handleSubmit((values) => saveProfile.mutate(values))}>
        <label className="form-control min-w-0"><span className="label-text">Full name</span><input className="input input-bordered w-full" {...profileForm.register("full_name")} />{profileForm.formState.errors.full_name && <small className="block leading-5 text-sm text-error">{profileForm.formState.errors.full_name.message}</small>}</label>
        <label className="form-control min-w-0"><span className="label-text">Email address</span><input type="email" className="input input-bordered w-full" {...profileForm.register("email")} />{profileForm.formState.errors.email && <small className="block leading-5 text-sm text-error">{profileForm.formState.errors.email.message}</small>}</label>
        <button className="btn btn-primary btn-sm sm:col-span-2 sm:justify-self-start" disabled={saveProfile.isPending}>{saveProfile.isPending && <LoaderCircle className="animate-spin" size={16} />}Save profile</button>
      </form>
    </section>
    <section className="rounded-2xl border border-base-300 bg-base-100 p-6">
      <h2 className="font-semibold">Personal appearance</h2><p className="mt-1 text-sm text-base-content/55">Your preference changes how this workspace looks on your devices.</p>
      <div className="mt-5 grid gap-3 sm:grid-cols-3">{[["light", "Light", "A bright, clear workspace"], ["dark", "Dark", "Comfortable in low light"], ["system", "System", "Follow your device settings"]].map(([value, title, copy]) => <button key={value} onClick={() => void updateTheme(value)} className={`rounded-xl border p-4 text-left transition hover:border-primary ${mode === value ? "border-primary bg-primary/5 ring-1 ring-primary" : "border-base-300"}`}><span className="font-medium">{title}</span><span className="mt-1 block text-xs text-base-content/50">{copy}</span></button>)}</div>
      <p className="mt-4 text-xs text-base-content/45">Workspace palette: {branding.active_theme}</p>
    </section>
    <section className="rounded-2xl border border-base-300 bg-base-100 p-6">
      <h2 className="font-semibold">Change password</h2><p className="mt-1 text-sm text-base-content/55">Enter your current password before choosing a new one.</p>
      <form
        className="mt-5 grid min-w-0 gap-5 sm:grid-cols-2"
        onSubmit={passwordForm.handleSubmit((values) => {
          setPasswordMessage("");
          setPasswordError("");
          savePassword.mutate(values);
        })}
      >
        <label className="form-control min-w-0">
          <span className="label-text">Current password</span>
          <input type="password" autoComplete="current-password" className="input input-bordered w-full" {...passwordForm.register("current_password")} />
          {passwordForm.formState.errors.current_password && <small className="mt-1 block text-sm leading-5 text-error">{passwordForm.formState.errors.current_password.message}</small>}
        </label>
        <label className="form-control min-w-0">
          <span className="label-text">New password</span>
          <input type="password" autoComplete="new-password" className="input input-bordered w-full" {...passwordForm.register("new_password")} />
          {passwordForm.formState.errors.new_password && <small className="mt-1 block text-sm leading-5 text-error">{passwordForm.formState.errors.new_password.message}</small>}
        </label>
        {passwordMessage && <div role="status" className="alert alert-success text-sm sm:col-span-2"><Check size={17} />{passwordMessage}</div>}
        {passwordError && <div role="alert" className="alert alert-error text-sm sm:col-span-2">{passwordError}</div>}
        <button type="submit" className="btn btn-outline btn-sm sm:col-span-2 sm:justify-self-start" disabled={savePassword.isPending}>
          {savePassword.isPending && <LoaderCircle className="animate-spin" size={16} />}
          {savePassword.isPending ? "Updating password..." : "Update password"}
        </button>
      </form>
    </section>
  </div>;
}
