"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { KeyRound, LoaderCircle, Pencil, Plus, ShieldCheck, Trash2, X } from "lucide-react";
import { useState, type FormEvent } from "react";
import { z } from "zod";
import { rolesApi, type Role, type RoleInput } from "./api";
import { useAuth } from "@/providers/auth-provider";

const builtInRoles = new Set(["SUPER_ADMIN", "ADMIN", "MEMBER"]);
const roleInputSchema = z.object({
  name: z.string().min(2).max(32).regex(/^[A-Z][A-Z0-9_]*$/, "Use uppercase letters, digits, and underscores; start with a letter."),
  description: z.string().max(255),
});

const emptyForm: RoleInput = { name: "", description: "" };

export function RolesManagement() {
  const queryClient = useQueryClient();
  const { user } = useAuth();
  const canManage = user?.role === "SUPER_ADMIN";
  const [editing, setEditing] = useState<Role | null | undefined>(undefined);
  const [form, setForm] = useState<RoleInput>(emptyForm);
  const [formError, setFormError] = useState("");
  const [notice, setNotice] = useState("");
  const [deleteTarget, setDeleteTarget] = useState<Role | null>(null);

  const rolesQuery = useQuery({
    queryKey: ["roles"],
    queryFn: rolesApi.list,
  });

  const saveRole = useMutation({
    mutationFn: ({ id, payload }: { id?: string; payload: RoleInput }) =>
      id ? rolesApi.update(id, payload) : rolesApi.create(payload),
    onSuccess: (_role, variables) => {
      setEditing(undefined);
      setForm(emptyForm);
      setFormError("");
      setNotice(variables.id ? "Role updated." : "Role created.");
      void queryClient.invalidateQueries({ queryKey: ["roles"] });
    },
    onError: (cause: Error) => setFormError(cause.message),
  });

  const deleteRole = useMutation({
    mutationFn: rolesApi.delete,
    onSuccess: () => {
      setDeleteTarget(null);
      setNotice("Role deleted.");
      void queryClient.invalidateQueries({ queryKey: ["roles"] });
    },
  });

  function startCreate() {
    setEditing(null);
    setForm(emptyForm);
    setFormError("");
    setNotice("");
  }

  function startEdit(role: Role) {
    setEditing(role);
    setForm({ name: role.name, description: role.description });
    setFormError("");
    setNotice("");
  }

  function closeForm() {
    setEditing(undefined);
    setForm(emptyForm);
    setFormError("");
  }

  function submitForm(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const parsed = roleInputSchema.safeParse(form);
    if (!parsed.success) {
      setFormError(parsed.error.issues[0]?.message ?? "Check the role details and try again.");
      return;
    }
    setFormError("");
    saveRole.mutate({ id: editing?.id, payload: parsed.data });
  }

  return (
    <div className="space-y-7">
      <header className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="text-sm text-base-content/50">Workspace administration</p>
          <h1 className="mt-1 text-3xl font-semibold">Roles</h1>
          <p className="mt-2 text-sm text-base-content/55">
            View workspace roles and manage custom role records.
          </p>
        </div>
        {canManage && (
          <button type="button" className="btn btn-primary btn-sm" onClick={startCreate}>
            <Plus size={16} />Create role
          </button>
        )}
      </header>

      <div role="note" className="alert alert-info text-sm">
        <ShieldCheck size={18} />
        <span>
          Built-in roles are protected. Custom roles are role records only and do not grant
          permissions by themselves.
          {!canManage && " Contact a super admin to create or change roles."}
        </span>
      </div>
      {notice && <div role="status" className="alert alert-success text-sm">{notice}</div>}
      {formError && <div role="alert" className="alert alert-error text-sm">{formError}</div>}
      {rolesQuery.isError && (
        <div role="alert" className="alert alert-error text-sm">
          Could not load roles: {rolesQuery.error.message}
          <button type="button" className="btn btn-ghost btn-xs ml-auto" onClick={() => void rolesQuery.refetch()}>
            Retry
          </button>
        </div>
      )}

      <section className="overflow-hidden rounded-2xl border border-base-300 bg-base-100">
        <div className="flex items-center gap-3 border-b border-base-200 p-4">
          <span className="grid size-9 place-items-center rounded-xl bg-primary/10 text-primary">
            <KeyRound size={17} />
          </span>
          <div>
            <h2 className="font-semibold">Workspace roles</h2>
            <p className="text-xs text-base-content/50">
              {rolesQuery.data?.length ?? 0} role{rolesQuery.data?.length === 1 ? "" : "s"}
            </p>
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="table">
            <thead>
              <tr><th>Role</th><th>Description</th><th>Type</th>{canManage && <th><span className="sr-only">Actions</span></th>}</tr>
            </thead>
            <tbody>
              {rolesQuery.isLoading && (
                <tr><td colSpan={canManage ? 4 : 3} className="py-12 text-center"><span className="loading loading-spinner text-primary" /></td></tr>
              )}
              {!rolesQuery.isLoading && !rolesQuery.isError && rolesQuery.data?.length === 0 && (
                <tr><td colSpan={canManage ? 4 : 3} className="py-12 text-center text-sm text-base-content/50">No roles found.</td></tr>
              )}
              {rolesQuery.data?.map((role) => {
                const isBuiltIn = builtInRoles.has(role.name);
                return (
                  <tr key={role.id}>
                    <td className="font-medium">{role.name.replaceAll("_", " ")}</td>
                    <td className="max-w-md text-sm text-base-content/65">{role.description || "—"}</td>
                    <td><span className={`badge badge-sm ${isBuiltIn ? "badge-outline" : "badge-primary badge-outline"}`}>{isBuiltIn ? "Built-in" : "Custom"}</span></td>
                    {canManage && (
                      <td>
                        {!isBuiltIn && (
                          <div className="flex justify-end gap-1">
                            <button type="button" className="btn btn-ghost btn-xs" onClick={() => startEdit(role)} aria-label={`Edit ${role.name} role`}>
                              <Pencil size={14} />Edit
                            </button>
                            <button type="button" className="btn btn-ghost btn-xs text-error" onClick={() => { deleteRole.reset(); setFormError(""); setDeleteTarget(role); }} aria-label={`Delete ${role.name} role`}>
                              <Trash2 size={14} />Delete
                            </button>
                          </div>
                        )}
                      </td>
                    )}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>

      {canManage && editing !== undefined && (
        <dialog open className="modal modal-open" aria-modal="true" aria-labelledby="role-form-title">
          <div className="modal-box max-w-lg">
            <div className="flex items-start justify-between gap-4">
              <div>
                <h2 id="role-form-title" className="text-xl font-semibold">{editing ? "Edit role" : "Create role"}</h2>
                <p className="mt-1 text-sm text-base-content/55">Role names must be uppercase and unique.</p>
              </div>
              <button type="button" className="btn btn-ghost btn-square btn-sm" onClick={closeForm} aria-label="Close dialog">
                <X size={17} />
              </button>
            </div>
            <form className="mt-6 grid gap-5" onSubmit={submitForm}>
              <label className="form-control">
                <span className="label-text">Role name</span>
                <input
                  autoComplete="off"
                  className="input input-bordered mt-2 w-full"
                  value={form.name}
                  onChange={(event) => setForm({ ...form, name: event.target.value.toUpperCase() })}
                  minLength={2}
                  maxLength={32}
                  pattern="[A-Z][A-Z0-9_]*"
                  required
                />
              </label>
              <label className="form-control">
                <span className="label-text">Description</span>
                <textarea
                  className="textarea textarea-bordered mt-2 w-full"
                  value={form.description}
                  onChange={(event) => setForm({ ...form, description: event.target.value })}
                  maxLength={255}
                  rows={3}
                />
              </label>
              {formError && <div role="alert" className="alert alert-error text-sm">{formError}</div>}
              <div className="modal-action mt-0">
                <button type="button" className="btn btn-ghost" onClick={closeForm}>Cancel</button>
                <button type="submit" className="btn btn-primary" disabled={saveRole.isPending}>
                  {saveRole.isPending && <LoaderCircle className="animate-spin" size={16} />}
                  {editing ? "Save changes" : "Create role"}
                </button>
              </div>
            </form>
          </div>
          <button type="button" className="modal-backdrop" onClick={closeForm} aria-label="Close dialog" />
        </dialog>
      )}

      {canManage && deleteTarget && (
        <dialog open className="modal modal-open" aria-modal="true" aria-labelledby="delete-role-title">
          <div className="modal-box max-w-md">
            <h2 id="delete-role-title" className="text-xl font-semibold">Delete {deleteTarget.name}?</h2>
            <p className="mt-2 text-sm text-base-content/60">
              Roles assigned to users cannot be deleted. The API will preserve the role if it is still in use.
            </p>
            {deleteRole.error && <div role="alert" className="alert alert-error mt-4 text-sm">{deleteRole.error.message}</div>}
            <div className="modal-action">
              <button type="button" className="btn btn-ghost" onClick={() => setDeleteTarget(null)}>Cancel</button>
              <button type="button" className="btn btn-error" disabled={deleteRole.isPending} onClick={() => deleteRole.mutate(deleteTarget.id)}>
                {deleteRole.isPending && <LoaderCircle className="animate-spin" size={16} />}
                Delete role
              </button>
            </div>
          </div>
          <button type="button" className="modal-backdrop" onClick={() => setDeleteTarget(null)} aria-label="Close dialog" />
        </dialog>
      )}
    </div>
  );
}
