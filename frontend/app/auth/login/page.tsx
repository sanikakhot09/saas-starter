import { AuthForm } from "@/features/auth/auth-form";
import { AuthenticatedUserRedirect } from "@/components/auth/authenticated-user-redirect";

export default function LoginPage() {
  return (
    <AuthenticatedUserRedirect>
      <AuthForm mode="login" />
    </AuthenticatedUserRedirect>
  );
}
