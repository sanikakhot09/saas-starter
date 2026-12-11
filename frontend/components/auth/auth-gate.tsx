"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import type { User } from "@/lib/api/client";
import { useAuth } from "@/providers/auth-provider";

export function AuthGate({
  children,
  roles,
}: {
  children: React.ReactNode;
  roles?: User["role"][];
}) {
  const { user, loading, authError, retrySession } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading && !user) router.replace("/auth/login");
    else if (!loading && user && roles && !roles.includes(user.role)) router.replace("/dashboard/profile");
  }, [loading, user, roles, router]);

  if (loading || !user || (roles && !roles.includes(user.role))) {
    if (!loading && !user && authError) {
      return <div className="grid min-h-screen place-items-center p-6"><div className="max-w-md space-y-4 text-center"><h1 className="text-xl font-semibold">Could not verify your session</h1><p role="alert" className="text-sm text-error">{authError}</p><button className="btn btn-primary" onClick={() => void retrySession()}>Try again</button></div></div>;
    }
    return <div className="grid min-h-screen place-items-center"><span className="loading loading-spinner loading-lg text-primary" /></div>;
  }
  return children;
}
