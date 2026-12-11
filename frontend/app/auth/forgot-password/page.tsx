import { Suspense } from "react";
import { AuthForm } from "@/features/auth/auth-form";

export default function ForgotPasswordPage() {
  return (
    <Suspense fallback={<div className="loading loading-spinner mx-auto" />}>
      <AuthForm mode="forgot" />
    </Suspense>
  );
}
