import { AuthForm } from "@/features/auth/auth-form";
import { AuthenticatedUserRedirect } from "@/components/auth/authenticated-user-redirect";

export default function RegisterPage() {
  return (
    <AuthenticatedUserRedirect>
      <AuthForm mode="register" />
    </AuthenticatedUserRedirect>
  );
}
