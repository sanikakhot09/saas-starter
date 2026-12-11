import type { Metadata } from "next";
import { cacheLife } from "next/cache";
import { Geist, Geist_Mono } from "next/font/google";
import { connection } from "next/server";
import { AppProviders } from "@/providers/app-providers";
import { defaultBranding, loadPublicBranding } from "@/lib/branding";
import "./globals.css";

export const instant = false;

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export async function generateMetadata(): Promise<Metadata> {
  "use cache";
  cacheLife("minutes");
  const branding = await loadPublicBranding();
  return {
    title: branding.app_name,
    description: branding.app_tagline,
    icons: branding.app_favicon ? { icon: branding.app_favicon } : undefined,
  };
}

export default async function RootLayout({ children }: LayoutProps<"/">) {
  await connection();
  const branding = await loadPublicBranding();
  const selectedPalette = branding.active_theme.startsWith("custom-")
    ? branding.custom_palettes[Number(branding.active_theme.slice(-1)) - 1]
    : undefined;
  const theme = selectedPalette ? "corporate" : branding.active_theme;
  const cssVariables = selectedPalette
    ? ({
        "--p": selectedPalette.primary,
        "--s": selectedPalette.secondary,
        "--a": selectedPalette.accent,
        "--color-primary": selectedPalette.primary,
        "--color-secondary": selectedPalette.secondary,
        "--color-accent": selectedPalette.accent,
      } as React.CSSProperties)
    : undefined;
  return (
    <html
      lang="en"
      data-theme={theme || defaultBranding.active_theme}
      style={cssVariables}
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col">
        <AppProviders branding={branding}>{children}</AppProviders>
      </body>
    </html>
  );
}
