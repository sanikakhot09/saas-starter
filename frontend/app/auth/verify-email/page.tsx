"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { authApi } from "@/features/auth/api";

function VerifyEmailContent() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const startedToken = useRef<string | null>(null);
  const [result, setResult] = useState<{ message: string; error: boolean } | null>(null);

  useEffect(() => {
    const token = searchParams.get("token");
    if (!token) return;
    if (startedToken.current === token) return;
    startedToken.current = token;

    void authApi.verifyEmail(token)
      .then(() => router.replace("/auth/login?verified=1"))
      .catch((cause: unknown) => setResult({
        message: cause instanceof Error ? cause.message : "Email verification failed.",
        error: true,
      }));
  }, [router, searchParams]);

  const token = searchParams.get("token");
  const error = result?.error ?? !token;
  const message = result?.message ?? (error ? "The verification link is missing its token." : "Verifying your email address…");
  return <div className={`alert ${error ? "alert-error" : "alert-success"}`} role="status">{message}</div>;
}

export default function VerifyEmailPage() {
  return <div className="space-y-5"><h1 className="text-2xl font-semibold">Email verification</h1><Suspense fallback={<span className="loading loading-spinner" />}><VerifyEmailContent /></Suspense><Link className="link link-primary" href="/auth/login">Continue to sign in</Link></div>;
}
