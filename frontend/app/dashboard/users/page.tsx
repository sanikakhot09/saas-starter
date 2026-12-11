"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { KeyRound, Search, Trash2, UserPlus, Users, X } from "lucide-react";
import { useState } from "react";
import { UserAvatar } from "@/components/common/user-avatar";
import { authApi } from "@/features/auth/api";
import { rolesApi } from "@/features/roles/api";
import { apiRequest, type User } from "@/lib/api/client";
import { useAuth } from "@/providers/auth-provider";

type UserList = { items: User[]; total: number; page: number; page_size: number };

export default function UsersPage() {
  const client = useQueryClient();
  const { user: actor } = useAuth();
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({ username: "", email: "", password: "", isadmin: false });
  const [resetEmailSent, setResetEmailSent] = useState(false);
  const [error, setError] = useState("");
  const { data, isLoading } = useQuery({
    queryKey: ["users", search, page],
    queryFn: () => apiRequest<UserList>(`/users?search=${encodeURIComponent(search)}&page=${page}&page_size=20`),
  });
  const rolesQuery = useQuery({
    queryKey: ["roles", "dropdown"],
    queryFn: rolesApi.dropdown,
    enabled: actor?.role === "SUPER_ADMIN" || actor?.role === "ADMIN",
  });
  const createUser = useMutation({
    mutationFn: () => apiRequest("/auth/users", { method: "POST", body: JSON.stringify(form) }),
    onSuccess: () => {
      setShowCreate(false);
      setForm({ username: "", email: "", password: "", isadmin: false });
      setError("");
      void client.invalidateQueries({ queryKey: ["users"] });
    },
    onError: (cause: Error) => setError(cause.message),
  });
  const toggleActive = useMutation({
    mutationFn: (user: User) => apiRequest(`/users/${user.id}/status`, {
      method: "PATCH", body: JSON.stringify({ is_active: !user.is_active }),
    }),
    onSuccess: () => void client.invalidateQueries({ queryKey: ["users"] }),
    onError: (cause: Error) => setError(cause.message),
  });
  const changeRole = useMutation({
    mutationFn: ({ id, role }: { id: string; role: string }) => apiRequest(`/users/${id}/role`, {
      method: "PATCH", body: JSON.stringify({ role }),
    }),
    onSuccess: () => void client.invalidateQueries({ queryKey: ["users"] }),
    onError: (cause: Error) => setError(cause.message),
  });
  const requestPasswordReset = useMutation({
    mutationFn: (email: string) => authApi.requestPasswordReset(email),
    onSuccess: () => setResetEmailSent(true),
    onError: (cause: Error) => setError(cause.message),
  });
  const deleteUser = useMutation({
    mutationFn: (user: User) => apiRequest(`/users/${user.id}`, { method: "DELETE" }),
    onSuccess: () => void client.invalidateQueries({ queryKey: ["users"] }),
    onError: (cause: Error) => setError(cause.message),
  });
  const totalPages = Math.max(1, Math.ceil((data?.total ?? 0) / 20));

  return <div className="space-y-7">
    <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end"><div><p className="text-sm text-base-content/50">Workspace administration</p><h1 className="mt-1 text-3xl font-semibold">People</h1><p className="mt-2 text-sm text-base-content/55">Manage access and keep your team moving.</p></div><button className="btn btn-primary btn-sm" onClick={() => setShowCreate(true)}><UserPlus size={16} />Add a person</button></div>
    {error && <div role="alert" className="alert alert-error">{error}</div>}
    {rolesQuery.error && <div role="alert" className="alert alert-error">{rolesQuery.error.message}</div>}
    <section className="overflow-hidden rounded-2xl border border-base-300 bg-base-100">
      <div className="flex flex-col gap-3 border-b border-base-200 p-4 sm:flex-row sm:items-center sm:justify-between"><div className="flex items-center gap-2"><Users size={18} className="text-primary" /><span className="font-semibold">Team members</span><span className="badge badge-ghost">{data?.total ?? 0}</span></div><label className="input input-bordered input-sm flex w-full items-center gap-2 sm:max-w-xs"><Search size={15} className="text-base-content/45" /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search people…" /></label></div>
      <div className="overflow-x-auto"><table className="table"><thead><tr><th>Person</th><th>Role</th><th>Status</th><th>Joined</th><th><span className="sr-only">Actions</span></th></tr></thead><tbody>
        {isLoading && <tr><td colSpan={5} className="py-12 text-center"><span className="loading loading-spinner text-primary" /></td></tr>}
        {!isLoading && data?.items.length === 0 && <tr><td colSpan={5} className="py-12 text-center text-sm text-base-content/50">No team members match that search.</td></tr>}
        {data?.items.map((user) => <tr key={user.id}>
          <td><div className="flex items-center gap-3"><UserAvatar fullName={user.full_name} email={user.email} avatarUrl={user.avatar_url} size="md" /><div><p className="font-medium">{user.full_name}</p><p className="text-xs text-base-content/50">{user.email}</p></div></div></td>
          <td>{actor?.role === "SUPER_ADMIN" && user.role !== "SUPER_ADMIN" && rolesQuery.data ? <select aria-label={`Role for ${user.full_name}`} className="select select-bordered select-xs" value={user.role} onChange={(event) => changeRole.mutate({ id: user.id, role: event.target.value })} disabled={changeRole.isPending}><option value={user.role}>{user.role.replaceAll("_", " ")}</option>{rolesQuery.data.filter((role) => role.value !== user.role).map((role) => <option key={role.value} value={role.value}>{role.label}</option>)}</select> : <span className="badge badge-outline">{user.role.replaceAll("_", " ")}</span>}</td>
          <td><span className={`badge badge-sm ${user.is_active ? "badge-success badge-outline" : "badge-ghost"}`}>{user.is_active ? "Active" : "Inactive"}</span></td>
          <td className="text-xs text-base-content/50">{user.created_at ? new Date(user.created_at).toLocaleDateString() : "—"}</td>
          <td><div className="flex items-center justify-end gap-1">
            {actor?.role === "SUPER_ADMIN" && user.role === "ADMIN" && <button className="btn btn-ghost btn-xs" title="Send password reset email" aria-label={`Send password reset email to ${user.full_name}`} onClick={() => requestPasswordReset.mutate(user.email)} disabled={requestPasswordReset.isPending}><KeyRound size={14} />Reset</button>}
            {user.role !== "SUPER_ADMIN" && <button className="btn btn-ghost btn-xs" onClick={() => toggleActive.mutate(user)} disabled={toggleActive.isPending}>{user.is_active ? "Deactivate" : "Activate"}</button>}
            {user.role !== "SUPER_ADMIN" && user.id !== actor?.id && <button className="btn btn-ghost btn-xs text-error" title="Delete user" aria-label={`Delete ${user.full_name}`} onClick={() => {
              if (window.confirm(`Delete ${user.full_name}? This cannot be undone.`)) deleteUser.mutate(user);
            }} disabled={deleteUser.isPending}><Trash2 size={14} />Delete</button>}
          </div></td>
        </tr>)}
      </tbody></table></div>
      {!isLoading && totalPages > 1 && <div className="flex items-center justify-between border-t border-base-200 px-4 py-3"><span className="text-xs text-base-content/50">Page {page} of {totalPages}</span><div className="join"><button className="btn btn-ghost btn-xs join-item" disabled={page <= 1} onClick={() => setPage((value) => value - 1)}>Previous</button><button className="btn btn-ghost btn-xs join-item" disabled={page >= totalPages} onClick={() => setPage((value) => value + 1)}>Next</button></div></div>}
    </section>
    {showCreate && <dialog open className="modal modal-open"><div className="modal-box max-h-[calc(100dvh-2rem)] max-w-lg overflow-y-auto"><div className="flex items-start justify-between"><div><h2 className="text-xl font-semibold">Invite a teammate</h2><p className="mt-1 text-sm text-base-content/55">Create a new account for your workspace.</p></div><button className="btn btn-ghost btn-square btn-sm" onClick={() => setShowCreate(false)} aria-label="Close dialog"><X size={17} /></button></div>
      <form className="mt-6 flex min-w-0 flex-col gap-5" onSubmit={
        (event) => { event.preventDefault(); createUser.mutate(); 

        }}>
          <label className="form-control min-w-0">
            <span className="label-text">Username</span>
             <input className="input input-bordered w-full" required minLength={2} maxLength={120} value={form.username} onChange={(event) => setForm({ ...form, username: event.target.value })} />
             </label>
             <br />
          <label className="form-control min-w-0">
            <span className="label-text">Email address</span>
            <input type="email" className="input input-bordered w-full" required value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })} />
            </label>
            <br/>
            <label className="form-control min-w-0">
              <span className="label-text">Temporary password</span>
              <input type="password" className="input input-bordered w-full" required minLength={8} maxLength={128} value={form.password} onChange={(event) => setForm({ ...form, password: event.target.value })} />
              </label>
              {actor?.role === "SUPER_ADMIN" && <label className="label cursor-pointer justify-start gap-3">
                <input type="checkbox" className="checkbox checkbox-primary" checked={form.isadmin} onChange={(event) => setForm({ ...form, isadmin: event.target.checked })} />
                <span>
                  <span className="block font-medium">Administrator</span>
                  <span className="text-xs text-base-content/50">Grant administrator permissions to this account.</span>
                  </span>
                  </label>}
                  <br />
                  <div className="modal-action flex-wrap">
                    <br />
                    <button type="button" className="btn btn-ghost" onClick={() => setShowCreate(false)}>Cancel</button>
                    <button className="btn btn-primary" disabled={createUser.isPending}>{createUser.isPending && <span className="loading loading-spinner loading-xs" />}Create account</button>
                    </div>
                    </form>
                  </div>
                  <form method="dialog" className="modal-backdrop"><button onClick={() => setShowCreate(false)}>close</button></form></dialog>}
    {resetEmailSent && <dialog open className="modal modal-open" aria-modal="true" aria-labelledby="password-reset-title"><div className="modal-box"><h2 id="password-reset-title" className="text-xl font-semibold">Password reset email sent</h2><p className="mt-2 text-sm text-base-content/60">A one-time reset link was sent to the account&apos;s registered email address. It expires in 15 minutes.</p><div className="modal-action flex-wrap"><button className="btn btn-primary" onClick={() => setResetEmailSent(false)}>Done</button></div></div></dialog>}
  </div>;
}
