import { apiRequest } from "@/lib/api/client";

export type Role = {
  id: string;
  name: string;
  description: string;
};

export type RoleInput = {
  name: string;
  description: string;
};

export type RoleDropdownOption = {
  value: string;
  label: string;
};

export const rolesApi = {
  async list() {
    const result = await apiRequest<{ items: Role[] }>("/roles");
    return result.items;
  },
  async dropdown() {
    const result = await apiRequest<{ items: RoleDropdownOption[] }>("/roles/dropdown");
    return result.items;
  },
  async create(payload: RoleInput) {
    const result = await apiRequest<{ role: Role }>("/roles", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    return result.role;
  },
  async update(id: string, payload: RoleInput) {
    const result = await apiRequest<{ role: Role }>(`/roles/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
    return result.role;
  },
  async delete(id: string) {
    return apiRequest<null>(`/roles/${id}`, { method: "DELETE" });
  },
};
