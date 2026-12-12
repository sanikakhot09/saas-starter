"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/auth-provider";

export function AuthenticatedUserRedirect({
  children,
}: {
  children: React.ReactNode;
}) {
  const { user, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading && user) {
      router.replace(user.role === "MEMBER" ? "/dashboard/profile" : "/dashboard");
    }
  }, [loading, user, router]);

  if (loading || user) {
    return (
      <div className="grid min-h-40 place-items-center">
        <span className="loading loading-spinner loading-lg text-primary" />
      </div>
    );
  }

  return children;
}
