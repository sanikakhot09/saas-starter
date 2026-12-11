"use client";

import type { Branding } from "@/lib/branding";
import { AuthProvider } from "./auth-provider";
import { QueryProvider } from "./query-provider";
import { ThemeProvider } from "./theme-provider";

export function AppProviders({
  children,
  branding,
}: {
  children: React.ReactNode;
  branding: Branding;
}) {
  return (
    <AuthProvider>
      <ThemeProvider initialBranding={branding}>
        <QueryProvider>{children}</QueryProvider>
      </ThemeProvider>
    </AuthProvider>
  );
}
