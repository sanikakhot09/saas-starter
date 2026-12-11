import { z } from "zod";

export const loginSchema = z.object({
  email: z.email(),
  password: z.string().min(1, "Enter your password").max(128),
});

export const registerSchema = z.object({
  full_name: z.string().trim().min(2).max(120),
  email: z.email(),
  password: z.string().min(8).max(128),
  confirm_password: z.string().min(8).max(128),
}).refine((values) => values.password === values.confirm_password, {
  path: ["confirm_password"],
  message: "Password and confirm password must match",
});

export const forgotPasswordSchema = z.object({
  email: z.email(),
});

export const resetPasswordSchema = z.object({
  token: z.string().min(20).max(256),
  password: z.string().min(8).max(128),
  confirm_password: z.string().min(8).max(128),
}).refine((values) => values.password === values.confirm_password, {
  path: ["confirm_password"],
  message: "New password and confirm password must match",
});

export type LoginForm = z.infer<typeof loginSchema>;
export type RegisterForm = z.infer<typeof registerSchema>;
