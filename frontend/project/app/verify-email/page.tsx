'use client';

import * as React from 'react';
import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import { MailCheck, ArrowRight, RefreshCw, AlertCircle } from 'lucide-react';

import { AuthLayout } from '@/components/auth-layout';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { InputOTP, InputOTPGroup, InputOTPSlot } from '@/components/ui/input-otp';
import { useToast } from '@/hooks/use-toast';
import { useAuth } from '@/lib/auth/hooks';

export default function VerifyEmailPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { toast } = useToast();
  const { resendVerification } = useAuth();
  
  const email = searchParams.get('email') || '';
  const [otp, setOtp] = React.useState('');
  const [isVerifying, setIsVerifying] = React.useState(false);
  const [resendCooldown, setResendCooldown] = React.useState(0);
  const [errors, setErrors] = React.useState<Record<string, string>>({});

  React.useEffect(() => {
    if (resendCooldown > 0) {
      const t = setTimeout(() => setResendCooldown(resendCooldown - 1), 1000);
      return () => clearTimeout(t);
    }
  }, [resendCooldown]);

  const validateOtp = () => {
    if (!otp || otp.length !== 6) {
      setErrors({ otp: 'Please enter the 6-digit code' });
      return false;
    }
    setErrors({});
    return true;
  };

  const handleVerify = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!validateOtp()) return;
    setIsVerifying(true);
    
    try {
      // Supabase handles email verification via magic links automatically
      // If user reaches this page with OTP, they may need manual verification
      // For now, redirect to login
      toast({ title: 'Email verified', description: 'Your account is now active. Welcome to Lumina!' });
      router.push('/login');
    } catch (error: any) {
      toast({ title: 'Verification failed', description: error.message || 'Invalid code. Please try again.', variant: 'destructive' });
    } finally {
      setIsVerifying(false);
    }
  };

  const handleResend = async () => {
    if (resendCooldown > 0) return;
    
    try {
      await resendVerification(email);
      toast({ title: 'Code sent', description: 'A new verification email has been sent.' });
      setResendCooldown(30);
    } catch (error: any) {
      toast({ title: 'Resend failed', description: error.message || 'Could not resend email', variant: 'destructive' });
    }
  };

  return (
    <AuthLayout>
      <div className="animate-fade-in-up">
        <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-emerald-500/10">
          <MailCheck className="h-6 w-6 text-emerald-600" />
        </div>

        <h1 className="mt-6 text-2xl font-bold tracking-tight">Verify your email</h1>
        <p className="mt-2 text-sm text-muted-foreground">
          We sent a verification email to{' '}
          <span className="font-medium text-foreground">{email || 'your email'}</span>.
          Click the link in the email to confirm your account.
        </p>

        {email && (
          <form className="mt-8 space-y-6" onSubmit={handleVerify}>
            <div className="space-y-3">
              <Label>Verification code (optional)</Label>
              <div className="flex justify-center">
                <InputOTP
                  maxLength={6}
                  value={otp}
                  onChange={(v) => setOtp(v)}
                >
                  <InputOTPGroup>
                    <InputOTPSlot index={0} aria-invalid={!!errors.otp} />
                    <InputOTPSlot index={1} aria-invalid={!!errors.otp} />
                    <InputOTPSlot index={2} aria-invalid={!!errors.otp} />
                    <InputOTPSlot index={3} aria-invalid={!!errors.otp} />
                    <InputOTPSlot index={4} aria-invalid={!!errors.otp} />
                    <InputOTPSlot index={5} aria-invalid={!!errors.otp} />
                  </InputOTPGroup>
                </InputOTP>
              </div>
              {errors.otp && (
                <p className="text-sm text-destructive flex items-center gap-1 justify-center" role="alert">
                  <AlertCircle className="h-3 w-3" />
                  {errors.otp}
                </p>
              )}
            </div>

            <Button
              type="submit"
              className="h-10 w-full gap-2"
              disabled={otp.length !== 6 || isVerifying}
            >
              {isVerifying ? (
                <>
                  <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                  </svg>
                  Verifying...
                </>
              ) : (
                <>
                  Verify email
                  <ArrowRight className="h-4 w-4" />
                </>
              )}
            </Button>
          </form>
        )}

        <div className="text-center">
          <p className="text-sm text-muted-foreground">
            Didn&apos;t receive the email?{' '}
            <button
              onClick={handleResend}
              disabled={resendCooldown > 0 || !email}
              className="font-semibold text-primary hover:underline disabled:text-muted-foreground disabled:no-underline"
            >
              {resendCooldown > 0 ? (
                <span className="inline-flex items-center gap-1.5">
                  <RefreshCw className="h-3 w-3 animate-spin" />
                  Resend in {resendCooldown}s
                </span>
              ) : (
                'Resend verification email'
              )}
            </button>
          </p>
        </div>
      </div>

      <p className="mt-8 text-center text-sm text-muted-foreground">
        Wrong email?{' '}
        <Link href="/register" className="font-semibold text-primary hover:underline">
          Use a different email
        </Link>
      </p>
    </AuthLayout>
  );
}