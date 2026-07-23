'use client';

import { Sparkles } from 'lucide-react';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { ScrollArea } from '@/components/ui/scroll-area';
import type { ChatSession } from '@/lib/api/types';

interface ChatSessionSidebarProps {
  sessions: ChatSession[] | undefined;
  isLoading: boolean;
  selectedSessionId: string;
  onSelect: (id: string) => void;
  onNewSession: () => void;
}

export function ChatSessionSidebar({
  sessions,
  isLoading,
  selectedSessionId,
  onSelect,
  onNewSession,
}: ChatSessionSidebarProps) {
  return (
    <aside className="flex flex-col border-r bg-background hidden lg:block w-80 shrink-0">
      <div className="flex h-full flex-col">
        <div className="border-b px-4 py-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold">Conversations</h3>
            <Button variant="ghost" size="icon" className="h-8 w-8" onClick={onNewSession}>
              <Sparkles className="h-4 w-4" />
            </Button>
          </div>
          <p className="mt-1 text-xs text-muted-foreground">
            {sessions?.length || 0} conversations
          </p>
        </div>

        <ScrollArea className="flex-1">
          <div className="p-2 space-y-1">
            {isLoading ? (
              Array.from({ length: 5 }).map((_, i) => (
                <div key={i} className="px-3 py-2 animate-pulse">
                  <div className="h-4 w-3/4 bg-muted rounded" />
                  <div className="mt-1 h-3 w-1/2 bg-muted rounded" />
                </div>
              ))
            ) : sessions?.map((s) => (
              <button
                key={s.id}
                onClick={() => onSelect(s.id)}
                className={cn(
                  'w-full text-left rounded-lg px-3 py-2 text-sm transition-colors',
                  selectedSessionId === s.id
                    ? 'bg-primary/10 text-primary'
                    : 'hover:bg-muted/50'
                )}
              >
                <div className="font-medium truncate">{s.title}</div>
                <div className="text-xs text-muted-foreground truncate">
                  {new Date(s.updated_at || s.created_at).toLocaleDateString()}
                </div>
              </button>
            )) || (
              <div className="px-3 py-4 text-center text-sm text-muted-foreground">
                No conversations yet. Start a new one!
              </div>
            )}
          </div>
        </ScrollArea>
      </div>
    </aside>
  );
}
