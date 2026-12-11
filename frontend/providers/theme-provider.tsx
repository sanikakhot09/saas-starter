"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { Branding } from "@/lib/branding";
import { apiRequest } from "@/lib/api/client";
import { useAuth } from "./auth-provider";

type ThemeContextValue = {
  branding: Branding;
  mode: "light" | "dark" | "system";
  setBranding: (branding: Branding) => void;
  setMode: (mode: "light" | "dark" | "system") => void;
  applyTheme: (theme: string, palettes?: Branding["custom_palettes"]) => void;
};

const ThemeContext = createContext<ThemeContextValue | null>(null);

export function ThemeProvider({
  children,
  initialBranding,
}: {
  children: React.ReactNode;
  initialBranding: Branding;
}) {
  const [branding, setBranding] = useState(initialBranding);
  const [mode, setMode] = useState<"light" | "dark" | "system">("system");
  const { user } = useAuth();

  useEffect(() => {
    if (!user) return;
    let active = true;
    apiRequest<{ theme_mode: "light" | "dark" | "system" }>("/users/me")
      .then((profile) => {
        if (active) setMode(profile.theme_mode);
      })
      .catch((error: unknown) => {
        if (active) console.error("Could not load personal theme preference", error);
      });
    return () => {
      active = false;
    };
  }, [user]);

  useEffect(() => {
    const root = document.documentElement;
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const paletteIndex = Number(branding.active_theme.replace("custom-", "")) - 1;
    const palette = branding.active_theme.startsWith("custom-")
      ? branding.custom_palettes[paletteIndex]
      : null;
    const apply = () => {
      const personalDark =
        user !== null && (mode === "dark" || (mode === "system" && media.matches));
      root.setAttribute(
        "data-theme",
        personalDark ? "dracula" : palette ? "corporate" : branding.active_theme,
      );
      root.style.colorScheme = personalDark ? "dark" : "light";
      if (palette) {
        root.style.setProperty("--p", palette.primary);
        root.style.setProperty("--s", palette.secondary);
        root.style.setProperty("--a", palette.accent);
        root.style.setProperty("--color-primary", palette.primary);
        root.style.setProperty("--color-secondary", palette.secondary);
        root.style.setProperty("--color-accent", palette.accent);
      } else {
        root.style.removeProperty("--p");
        root.style.removeProperty("--s");
        root.style.removeProperty("--a");
        root.style.removeProperty("--color-primary");
        root.style.removeProperty("--color-secondary");
        root.style.removeProperty("--color-accent");
      }
    };
    apply();
    media.addEventListener("change", apply);
    return () => media.removeEventListener("change", apply);
  }, [branding, mode, user]);

  const applyTheme = useCallback((theme: string, palettes = branding.custom_palettes) => {
    setBranding({ ...branding, active_theme: theme, custom_palettes: palettes });
  }, [branding]);
  const value = useMemo(
    () => ({ branding, mode, setBranding, setMode, applyTheme }),
    [branding, mode, applyTheme],
  );
  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

export function useTheme() {
  const value = useContext(ThemeContext);
  if (!value) throw new Error("useTheme must be used within ThemeProvider");
  return value;
}
