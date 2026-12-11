import { Suspense } from "react";
import { AuthForm } from "@/features/auth/auth-form";

export default function ResetPasswordPage() {
  return <Suspense fallback={<div className="loading loading-spinner mx-auto" />}><AuthForm mode="reset" /></Suspense>;
}
