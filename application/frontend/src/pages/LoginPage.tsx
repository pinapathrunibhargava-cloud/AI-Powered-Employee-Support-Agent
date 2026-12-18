import { useState, type FormEvent } from 'react';
import {
  ArrowRight,
  Eye,
  EyeOff,
  FlaskConical,
  Loader2,
  Lock,
  Mail,
  UserCheck,
  Users,
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { LoginVisualPanel } from '@/components/auth/LoginVisualPanel';
import { BrandMark } from '@/components/layout/BrandMark';
import { AlertBanner } from '@/components/ui/AlertBanner';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { useAuth } from '@/hooks/useAuth';
import { normalizeApiError } from '@/services/apiClient';
import type { UserRole } from '@/types';

interface FormErrors {
  email?: string;
  password?: string;
}

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export function LoginPage() {
  const {
    login,
    enterDemoPreview,
    sessionExpiredNotice,
    clearSessionExpiredNotice,
  } = useAuth();
  const navigate = useNavigate();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(false);

  const [fieldErrors, setFieldErrors] = useState<FormErrors>({});
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  function validateForm(): FormErrors {
    const errors: FormErrors = {};
    const trimmedEmail = email.trim();

    if (!trimmedEmail) {
      errors.email = 'Corporate email address is required.';
    } else if (!EMAIL_REGEX.test(trimmedEmail)) {
      errors.email = 'Enter a valid corporate email address.';
    }

    if (!password) {
      errors.password = 'Password is required.';
    } else if (password.length < 6) {
      errors.password = 'Password must be at least 6 characters.';
    }

    return errors;
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitError(null);
    clearSessionExpiredNotice();

    const validationErrors = validateForm();
    setFieldErrors(validationErrors);
    if (Object.keys(validationErrors).length > 0) {
      return;
    }

    setIsSubmitting(true);
    try {
      const authenticatedUser = await login({
        email: email.trim(),
        password,
        rememberMe,
      });
      navigate(authenticatedUser.role === 'hr' ? '/hr' : '/employee', {
        replace: true,
      });
    } catch (error) {
      const normalized = normalizeApiError(error);
      setSubmitError(normalized.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  function handleDemoPreview(role: UserRole) {
    const demoUser = enterDemoPreview(role);
    navigate(demoUser.role === 'hr' ? '/hr' : '/employee', { replace: true });
  }

  return (
    <div className="flex min-h-screen bg-slate-50">
      <LoginVisualPanel />

      <div className="flex flex-1 flex-col justify-center px-6 py-10 sm:px-10 lg:px-14">
        <div className="mx-auto w-full max-w-md">
          {/* Mobile / Tablet Brand Header */}
          <div className="mb-8 lg:hidden">
            <BrandMark />
          </div>

          <div className="rounded-2xl border border-slate-200/90 bg-white p-7 shadow-elevated sm:p-8">
            <div className="mb-6">
              <h1 className="font-display text-2xl font-bold tracking-tight text-slate-900">
                Sign in to your account
              </h1>
              <p className="mt-1.5 text-sm text-slate-500">
                Enter your assigned organization credentials to access your role workspace.
              </p>
            </div>

            {sessionExpiredNotice && !submitError ? (
              <AlertBanner
                variant="warning"
                title="Session ended"
                message={sessionExpiredNotice}
                onDismiss={clearSessionExpiredNotice}
                className="mb-5"
              />
            ) : null}

            {submitError ? (
              <AlertBanner
                variant="error"
                title="Sign-in unsuccessful"
                message={submitError}
                onDismiss={() => setSubmitError(null)}
                className="mb-5"
              />
            ) : null}

            <form onSubmit={handleSubmit} noValidate className="space-y-4">
              <div>
                <label
                  htmlFor="login-email"
                  className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-700"
                >
                  Corporate Email
                </label>
                <div className="relative">
                  <Mail className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                  <Input
                    id="login-email"
                    type="email"
                    autoComplete="email"
                    placeholder="name@company.com"
                    value={email}
                    hasError={Boolean(fieldErrors.email)}
                    aria-invalid={Boolean(fieldErrors.email)}
                    aria-describedby={fieldErrors.email ? 'login-email-error' : undefined}
                    onChange={(e) => {
                      setEmail(e.target.value);
                      if (fieldErrors.email) {
                        setFieldErrors((prev) => ({ ...prev, email: undefined }));
                      }
                    }}
                    className="pl-9"
                  />
                </div>
                {fieldErrors.email ? (
                  <p id="login-email-error" className="mt-1.5 text-xs font-medium text-rose-600">
                    {fieldErrors.email}
                  </p>
                ) : null}
              </div>

              <div>
                <label
                  htmlFor="login-password"
                  className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-700"
                >
                  Password
                </label>
                <div className="relative">
                  <Lock className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                  <Input
                    id="login-password"
                    type={showPassword ? 'text' : 'password'}
                    autoComplete="current-password"
                    placeholder="Enter your password"
                    value={password}
                    hasError={Boolean(fieldErrors.password)}
                    aria-invalid={Boolean(fieldErrors.password)}
                    aria-describedby={
                      fieldErrors.password ? 'login-password-error' : undefined
                    }
                    onChange={(e) => {
                      setPassword(e.target.value);
                      if (fieldErrors.password) {
                        setFieldErrors((prev) => ({ ...prev, password: undefined }));
                      }
                    }}
                    className="pl-9 pr-10"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((prev) => !prev)}
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                    className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded-md p-1 text-slate-400 transition-colors hover:bg-slate-100 hover:text-slate-600"
                  >
                    {showPassword ? (
                      <EyeOff className="h-4 w-4" />
                    ) : (
                      <Eye className="h-4 w-4" />
                    )}
                  </button>
                </div>
                {fieldErrors.password ? (
                  <p
                    id="login-password-error"
                    className="mt-1.5 text-xs font-medium text-rose-600"
                  >
                    {fieldErrors.password}
                  </p>
                ) : null}
              </div>

              <div className="flex items-center justify-between pt-1">
                <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-medium text-slate-600">
                  <input
                    type="checkbox"
                    checked={rememberMe}
                    onChange={(e) => setRememberMe(e.target.checked)}
                    className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                  />
                  <span>Remember me on this device</span>
                </label>
              </div>

              <Button
                type="submit"
                size="lg"
                disabled={isSubmitting}
                className="mt-2 w-full"
              >
                {isSubmitting ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    <span>Signing in...</span>
                  </>
                ) : (
                  <>
                    <span>Sign In</span>
                    <ArrowRight className="h-4 w-4" />
                  </>
                )}
              </Button>
            </form>

            {/* Isolated Frontend UI Preview Card */}
            <div className="mt-6 rounded-xl border border-slate-200 bg-slate-50/80 p-4">
              <div className="flex items-center gap-2 text-xs font-semibold text-slate-700">
                <FlaskConical className="h-3.5 w-3.5 text-indigo-600" />
                <span>Frontend UI Preview (Isolated Demo Data)</span>
              </div>
              <p className="mt-1 text-[11px] leading-relaxed text-slate-500">
                Backend authentication determines user roles in production. Use these
                isolated preview links to inspect each role workspace before connecting
                the FastAPI backend.
              </p>
              <div className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-2">
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => handleDemoPreview('employee')}
                  className="justify-start bg-white"
                >
                  <UserCheck className="h-3.5 w-3.5 text-blue-600" />
                  <span>Employee Portal</span>
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => handleDemoPreview('hr')}
                  className="justify-start bg-white"
                >
                  <Users className="h-3.5 w-3.5 text-indigo-600" />
                  <span>HR Dashboard</span>
                </Button>
              </div>
            </div>
          </div>

          <p className="mt-5 text-center text-xs text-slate-500">
            Access is restricted to provisioned employee and HR accounts. Contact HR
            administration for account assistance.
          </p>
        </div>
      </div>
    </div>
  );
}
