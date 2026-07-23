import { Suspense } from 'react';
import { ChatSkeleton } from '@/components/skeletons';

import { ChatClient } from './ChatClient';

export const metadata = {
  title: 'AI Chat — Lumina',
};

export default function ChatPage() {
  return (
    <Suspense fallback={<ChatSkeleton />}>
      <ChatClient />
    </Suspense>
  );
}
