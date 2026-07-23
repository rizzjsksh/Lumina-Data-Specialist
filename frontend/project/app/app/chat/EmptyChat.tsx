'use client';

import { useRouter, useSearchParams } from 'next/navigation';
import { Sparkles, AlertCircle } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { useIsCapabilityAvailable } from '@/lib/api/hooks';

export function EmptyChat() {
  const router = useRouter();
  const isChatAvailable = useIsCapabilityAvailable('chat');

  if (!isChatAvailable) {
    return (
      <div className="flex flex-col items-center justify-center py-20 text-center">
        <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-amber-500/10">
          <AlertCircle className="h-8 w-8 text-amber-600" />
        </div>
        <h2 className="mt-6 text-xl font-semibold">Chat unavailable</h2>
        <p className="mt-2 text-sm text-muted-foreground max-w-md">
          Chat requires a Professional plan or higher. Please upgrade to access AI chat.
        </p>
        <Button className="mt-4" onClick={() => router.push('/app/settings?tab=billing')}>
          View Plans
        </Button>
      </div>
    );
  }

  return (
    <div className="flex flex-col items-center justify-center py-20 text-center">
      <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-500 to-indigo-600 shadow-soft">
        <Sparkles className="h-8 w-8 text-white" />
      </div>
      <h2 className="mt-6 text-xl font-semibold">How can I help you today?</h2>
      <p className="mt-2 text-sm text-muted-foreground max-w-md">
        Ask me anything about your data. I can analyze trends, generate reports, create dashboards, and more.
      </p>
    </div>
  );
}
