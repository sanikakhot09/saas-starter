"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { ArrowRight, KeyRound, LoaderCircle, LockKeyhole, Mail, UserRound } from "lucide-react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { authApi } from "./api";
import { useAuth } from "@/providers/auth-provider";
import {
  forgotPasswordSchema,
  loginSchema,
  registerSchema,
  resetPasswordSchema,
} from "./schemas";

type FormMode = "login" | "register" | "forgot" | "reset";
type Values = { full_name?: string; email?: string; password?: string; confirm_password?: string; token?: string };

const schemas = {
  login: loginSchema,
  register: registerSchema,
  forgot: forgotPasswordSchema,
  reset: resetPasswordSchema,
};
const valuesSchema = z.object({
  full_name: z.string().optional(),
  email: z.string().optional(),
  password: z.string().optional(),
  confirm_password: z.string().optional(),
  token: z.string().optional(),
});

const labels: Record<FormMode, { title: string; subtitle: string; submit: string }> = {
  login: { title: "Welcome back", subtitle: "Sign in to pick up where you left off.", submit: "Sign in" },
  register: { title: "Create your account", subtitle: "A thoughtful workspace for your team starts here.", submit: "Create account" },
  forgot: { title: "Reset your password", subtitle: "Enter your registered email and we’ll send you a reset link if an account exists.", submit: "Send reset link" },
  reset: { title: "Choose a new password", subtitle: "Use at least 8 characters for your new password.", submit: "Update password" },
};

export function AuthForm({ mode }: { mode: FormMode }) {
  const router = useRouter();
  const query = useSearchParams();
  const { signIn } = useAuth();
  const [notice, setNotice] = useState(
    query.get("verified")
      ? "Account registered successfully. Your email is verified. You can now sign in."
      : query.get("registered")
        ? query.get("verification_required") === "1"
          ? "Verification link sent to your registered email. Please check your inbox and spam folder."
          : "Account registered successfully. You can now sign in."
      : query.get("reset")
        ? "Password updated. You can now sign in."
        : "",
  );
  const [error, setError] = useState("");
  const {
    register,
    handleSubmit,
    setError: setFieldError,
    formState: { errors, isSubmitting },
  } = useForm<Values>({
    resolver: zodResolver(valuesSchema),
    defaultValues: { token: query.get("token") ?? undefined },
  });

  const submit = handleSubmit(async (values) => {
    setError("");
    setNotice("");
    const validation = schemas[mode].safeParse(
      mode === "reset" ? { ...values, token: query.get("token") ?? values.token } : values,
    );
    if (!validation.success) {
      const issue = validation.error.issues[0];
      const field = issue.path[0];
      if (field === "full_name" || field === "email" || field === "password" || field === "confirm_password" || field === "token") {
        setFieldError(field, { message: issue.message });
      } else {
        setError(issue.message);
      }
      return;
    }
    try {
      if (mode === "login") {
        const user = await signIn(values.email ?? "", values.password ?? "");
        router.replace(user.role === "MEMBER" ? "/dashboard/profile" : "/dashboard");
      } else if (mode === "register") {
        const result = await authApi.register({
          full_name: values.full_name ?? "",
          email: values.email ?? "",
          password: values.password ?? "",
          confirm_password: values.confirm_password ?? "",
        });
        router.replace(
          result.verification_required
            ? "/auth/login?registered=1&verification_required=1"
            : "/auth/login?registered=1",
        );
      } else if (mode === "forgot") {
        await authApi.requestPasswordReset(values.email ?? "");
        setNotice("If an account exists for this email, a password reset link has been sent.");
      } else {
        await authApi.resetPassword(
          query.get("token") ?? values.token ?? "",
          values.password ?? "",
          values.confirm_password ?? "",
        );
        setNotice("Password updated. You can now sign in.");
        router.replace("/auth/login?reset=1");
      }
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Something went wrong. Please try again.");
    }
  });

  const heading = labels[mode];
  return (
    <form onSubmit={submit} className="space-y-5">
      <div>
        <p className="mb-2 text-sm font-semibold text-primary">SAAS STARTER / ACCOUNT</p>
        <h1 className="text-3xl font-semibold tracking-tight">{heading.title}</h1>
        <p className="mt-2 text-sm text-base-content/65">{heading.subtitle}</p>
      </div>
      {mode === "register" && (
        <label className="form-control w-full min-w-0">
          <span className="label-text mb-2 font-medium">Full name</span>
          <span className="input input-bordered flex w-full min-w-0 items-center gap-3">
            <UserRound size={17} className="text-base-content/45" />
            <input autoComplete="name" className="min-w-0 grow" placeholder="Alex Morgan" {...register("full_name")} />
          </span>
          {errors.full_name && <small className="mt-1 block leading-5 text-sm text-error">{errors.full_name.message}</small>}
        </label>
      )}
      {mode !== "reset" && (
        <label className="form-control w-full min-w-0">
          <span className="label-text mb-2 font-medium">Email address</span>
          <span className="input input-bordered flex w-full min-w-0 items-center gap-3">
            <Mail size={17} className="text-base-content/45" />
            <input autoComplete="email" type="email" className="min-w-0 grow" placeholder="you@company.com" {...register("email")} />
          </span>
          {errors.email && <small className="mt-1 block leading-5 text-sm text-error">{errors.email.message}</small>}
        </label>
      )}
      {mode === "reset" && !query.get("token") && (
        <label className="form-control w-full min-w-0">
          <span className="label-text mb-2 font-medium">Reset token</span>
          <input className="input input-bordered w-full" {...register("token")} />
        </label>
      )}
      {(mode === "login" || mode === "register" || mode === "reset") && (
        <label className="form-control w-full min-w-0">
          <span className="label-text mb-2 font-medium">{mode === "reset" ? "New password" : "Password"}</span>
          <span className="input input-bordered flex w-full min-w-0 items-center gap-3">
            {mode === "login" ? <LockKeyhole size={17} className="text-base-content/45" /> : <KeyRound size={17} className="text-base-content/45" />}
            <input
              autoComplete={mode === "login" ? "current-password" : "new-password"}
              type="password"
              className="min-w-0 grow"
              placeholder={
                mode === "register"
                  ? "At least 8 characters"
                  : mode === "reset"
                    ? "At least 8 characters"
                    : "Enter your password"
              }
              {...register("password")}
            />
          </span>
          {errors.password && <small className="mt-1 block leading-5 text-sm text-error">{errors.password.message}</small>}
        </label>
      )}
      {(mode === "register" || mode === "reset") && (
        <label className="form-control w-full min-w-0">
          <span className="label-text mb-2 font-medium">
            {mode === "register" ? "Confirm password" : "Confirm new password"}
          </span>
          <span className="input input-bordered flex w-full min-w-0 items-center gap-3">
            <KeyRound size={17} className="text-base-content/45" />
            <input
              autoComplete="new-password"
              type="password"
              className="min-w-0 grow"
              placeholder={mode === "register" ? "Re-enter your password" : "Re-enter new password"}
              {...register("confirm_password")}
            />
          </span>
          {errors.confirm_password && <small className="mt-1 block leading-5 text-sm text-error">{errors.confirm_password.message}</small>}
        </label>
      )}
      {mode === "login" && (
        <div className="flex justify-end pt-1">
          <Link className="link link-hover text-sm text-primary" href="/auth/forgot-password">Forgot password?</Link>
        </div>
      )}
      {error && <div role="alert" className="alert alert-error text-sm">{error}</div>}
      {notice && <div role="status" className="alert alert-success text-sm">{notice}</div>}
      <div className="pt-4">
        <button className="btn btn-primary w-full" type="submit" disabled={isSubmitting}>
          {isSubmitting ? <LoaderCircle className="animate-spin" size={18} /> : <>{heading.submit}<ArrowRight size={17} /></>}
        </button>
      </div>
      <p className="text-center text-sm text-base-content/65">
        {mode === "login" ? <>New to the workspace? <Link href="/auth/register" className="link link-primary font-semibold">Create an account</Link></> :
          mode === "register" ? <>Already have an account? <Link href="/auth/login" className="link link-primary font-semibold">Sign in</Link></> :
            <Link href="/auth/login" className="link link-primary font-semibold">Back to sign in</Link>}
      </p>
    </form>
  );
}
