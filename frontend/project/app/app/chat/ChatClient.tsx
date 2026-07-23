'use client';

import * as React from 'react';
import dynamic from 'next/dynamic';
import { useRouter, useSearchParams } from 'next/navigation';
import {
  Paperclip,
  Mic,
  Send,
  Sparkles,
  AlertCircle,
} from 'lucide-react';

import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { useToast } from '@/hooks/use-toast';
import {
  useChatSessions,
  useChatSession,
  useChatMessages,
  useCreateChatSession,
  useSendChatMessage,
  useIsCapabilityAvailable,
} from '@/lib/api/hooks';
import type { ChatMessage } from '@/lib/api/types';
import { MessageBubble, FormattedContent } from './MessageBubble';
import { StreamingMessage } from './StreamingMessage';
import { EmptyChat } from './EmptyChat';

const ChatSessionSidebar = dynamic(
  () => import('./ChatSessionSidebar').then((m) => m.ChatSessionSidebar),
  { ssr: false }
);

const AnalysisPanel = dynamic(
  () => import('./AnalysisPanel').then((m) => m.AnalysisPanel),
  { ssr: false }
);

export function ChatClient() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { toast } = useToast();

  const sessionId = searchParams.get('session') || '';
  const isChatAvailable = useIsCapabilityAvailable('chat');

  const { data: sessions, isLoading: sessionsLoading } = useChatSessions(1, 50);
  const { data: session, isLoading: sessionLoading } = useChatSession(sessionId);
  const { data: messages = [], isLoading: messagesLoading } = useChatMessages(sessionId);

  const createSessionMutation = useCreateChatSession();
  const sendMessageMutation = useSendChatMessage();

  const [input, setInput] = React.useState('');
  const [isStreaming, setIsStreaming] = React.useState(false);
  const [currentStep, setCurrentStep] = React.useState(0);
  const [selectedSessionId, setSelectedSessionId] = React.useState(sessionId);
  const scrollRef = React.useRef<HTMLDivElement>(null);

  const isLoading = sessionsLoading || sessionLoading || messagesLoading;

  React.useEffect(() => {
    if (!selectedSessionId && !sessionsLoading && sessions?.items?.length) {
      setSelectedSessionId(sessions.items[0].id);
    } else if (!selectedSessionId && !sessionsLoading && !sessions?.items?.length) {
      createSessionMutation.mutate({ title: 'New conversation' }, {
        onSuccess: (data: any) => {
          setSelectedSessionId(data.id);
          router.push(`/app/chat?session=${data.id}`, { scroll: false });
        },
      });
    }
  }, [sessionsLoading, sessions?.items?.length, selectedSessionId]);

  React.useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, isStreaming]);

  const handleSend = async () => {
    if (!input.trim() || !selectedSessionId) return;

    const userContent = input;
    setInput('');
    setIsStreaming(true);
    setCurrentStep(0);

    try {
      const stepInterval = setInterval(() => {
        setCurrentStep((prev) => {
          if (prev >= 6) {
            clearInterval(stepInterval);
            return 6;
          }
          return prev + 1;
        });
      }, 500);

      await sendMessageMutation.mutateAsync({
        sessionId: selectedSessionId,
        content: userContent,
      });

      clearInterval(stepInterval);
      setIsStreaming(false);
      setCurrentStep(6);
      toast({ title: 'Analysis complete' });
    } catch (error: any) {
      setIsStreaming(false);
      toast({
        title: 'Error',
        description: error.message || 'Failed to send message',
        variant: 'destructive',
      });
    }
  };

  const handleNewSession = () => {
    createSessionMutation.mutate({ title: 'New conversation' }, {
      onSuccess: (data: any) => {
        setSelectedSessionId(data.id);
        router.push(`/app/chat?session=${data.id}`, { scroll: false });
      },
    });
  };

  const handleSessionClick = (id: string) => {
    setSelectedSessionId(id);
    router.push(`/app/chat?session=${id}`, { scroll: false });
  };

  return (
    <div className="flex h-full">
      <ChatSessionSidebar
        sessions={sessions?.items}
        isLoading={sessionsLoading}
        selectedSessionId={selectedSessionId}
        onSelect={handleSessionClick}
        onNewSession={handleNewSession}
      />

      <div className="flex flex-1 flex-col">
        <div ref={scrollRef} className="flex-1 overflow-y-auto scrollbar-thin">
          <div className="mx-auto max-w-3xl px-4 py-6 md:px-6">
            {isLoading ? (
              <div className="flex flex-col items-center justify-center py-20">
                <div className="animate-spin h-8 w-8 border-2 border-primary border-t-transparent rounded-full" />
                <p className="mt-4 text-sm text-muted-foreground">Loading...</p>
              </div>
            ) : !isChatAvailable ? (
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
            ) : messages.length === 0 ? (
              <EmptyChat />
            ) : (
              <>
                {messages.map((msg: ChatMessage, i: number) => (
                  <MessageBubble
                    key={`${msg.id}-${i}`}
                    role={msg.role}
                    content={msg.content}
                    toolCalls={msg.tool_calls}
                    citations={msg.citations}
                  />
                ))}
                {isStreaming && <StreamingMessage currentStep={currentStep} />}
              </>
            )}
          </div>
        </div>

        <div className="border-t bg-background/80">
          <div className="mx-auto max-w-3xl px-4 py-4 md:px-6">
            {messages.length === 0 && (
              <div className="mb-3 flex flex-wrap gap-2">
                {[
                  'Show me revenue trends for the last quarter',
                  'Analyze customer churn by segment',
                  'Create a dashboard for sales performance',
                  "Find anomalies in last month's expenses",
                ].map((prompt) => (
                  <button
                    key={prompt}
                    onClick={() => setInput(prompt)}
                    className="rounded-full border bg-background px-3 py-1.5 text-xs font-medium text-muted-foreground transition-colors hover:border-primary/30 hover:text-foreground"
                  >
                    {prompt}
                  </button>
                ))}
              </div>
            )}

            <div className="relative rounded-2xl border bg-background shadow-soft focus-within:ring-2 focus-within:ring-primary/20">
              <Textarea
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    handleSend();
                  }
                }}
                placeholder={!isChatAvailable ? 'Upgrade to access chat' : 'Ask anything about your data...'}
                className="min-h-[60px] max-h-[200px] resize-none border-0 bg-transparent px-4 pt-3 pb-12 text-sm focus-visible:ring-0"
                disabled={!isChatAvailable || isStreaming}
              />
              <div className="absolute bottom-2 left-2 flex items-center gap-1">
                <Button variant="ghost" size="icon" className="h-8 w-8" type="button" disabled={!isChatAvailable}>
                  <Paperclip className="h-4 w-4 text-muted-foreground" />
                </Button>
                <Button variant="ghost" size="icon" className="h-8 w-8" type="button" disabled={!isChatAvailable}>
                  <Mic className="h-4 w-4 text-muted-foreground" />
                </Button>
              </div>
              <div className="absolute bottom-2 right-2">
                <Button
                  size="icon"
                  className="h-8 w-8"
                  onClick={handleSend}
                  disabled={!input.trim() || !isChatAvailable || isStreaming}
                  type="button"
                >
                  <Send className="h-4 w-4" />
                </Button>
              </div>
            </div>
            <p className="mt-2 text-center text-[11px] text-muted-foreground">
              Lumina can make mistakes. Verify important findings with the underlying SQL queries.
            </p>
          </div>
        </div>
      </div>

      <AnalysisPanel currentStep={currentStep} isStreaming={isStreaming} />
    </div>
  );
}
