export type Palette = {
  name: string;
  primary: string;
  secondary: string;
  accent: string;
};

export type Branding = {
  app_name: string;
  app_tagline: string;
  app_logo: string | null;
  app_favicon: string | null;
  footer_text: string;
  active_theme: string;
  custom_palettes: Palette[];
  allow_registration: boolean;
};

export const defaultBranding: Branding = {
  app_name: "SaaS Starter",
  app_tagline: "A calm, capable workspace for your team.",
  app_logo: null,
  app_favicon: null,
  footer_text: "Built for teams that do more.",
  active_theme: "corporate",
  custom_palettes: [
    { name: "Ocean", primary: "#2563eb", secondary: "#14b8a6", accent: "#f59e0b" },
    { name: "Forest", primary: "#15803d", secondary: "#65a30d", accent: "#d97706" },
    { name: "Violet", primary: "#7c3aed", secondary: "#db2777", accent: "#0891b2" },
  ],
  allow_registration: true,
};

export async function loadPublicBranding(): Promise<Branding> {
  const apiUrl =
    process.env.API_URL ??
    process.env.NEXT_PUBLIC_API_URL ??
    "http://localhost:8000/api/v1";
  try {
    const response = await fetch(`${apiUrl}/settings/public`, {
      cache: "no-store",
    });
    if (!response.ok) return defaultBranding;
    const result = (await response.json()) as {
      data?: Partial<Branding>;
    };
    return { ...defaultBranding, ...result.data };
  } catch (error) {
    if (!(error instanceof TypeError)) throw error;
    return defaultBranding;
  }
}
