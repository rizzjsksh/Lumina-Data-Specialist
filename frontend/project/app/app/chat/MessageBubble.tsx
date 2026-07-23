'use client';

import {
  Sparkles,
  Copy,
  ThumbsUp,
  ThumbsDown,
  RotateCcw,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';

function formatInline(text: string): string {
  return text
    .replace(/\*\*(.+?)\*\*/g, '<strong class="font-semibold">$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    .replace(/`(.+?)`/g, '<code class="rounded bg-muted px-1.5 py-0.5 text-xs">$1</code>');
}

function FormattedContent({ content }: { content: string }) {
  const lines = content.split('\n');
  return (
    <div className="space-y-2 leading-relaxed">
      {lines.map((line, i) => {
        if (line.startsWith('### ')) {
          return <h3 key={i} className="text-sm font-semibold mt-3">{line.slice(4)}</h3>;
        }
        if (line.startsWith('## ')) {
          return <h2 key={i} className="text-base font-semibold mt-3">{line.slice(3)}</h2>;
        }
        if (/^\d+\. /.test(line)) {
          return (
            <div key={i} className="flex gap-2 ml-2">
              <span className="font-medium">{line.match(/^\d+\./)?.[0]}</span>
              <span dangerouslySetInnerHTML={{ __html: formatInline(line.replace(/^\d+\. /, '')) }} />
            </div>
          );
        }
        if (line.startsWith('- ')) {
          return (
            <div key={i} className="flex gap-2 ml-2">
              <span className="text-muted-foreground">•</span>
              <span dangerouslySetInnerHTML={{ __html: formatInline(line.slice(2)) }} />
            </div>
          );
        }
        if (line.trim() === '') {
          return <div key={i} className="h-1" />;
        }
        return <p key={i} dangerouslySetInnerHTML={{ __html: formatInline(line) }} />;
      })}
    </div>
  );
}

function MessageBubble({
  role,
  content,
  toolCalls,
  citations,
  isStreaming,
}: {
  role: 'user' | 'assistant';
  content: string;
  toolCalls?: any[];
  citations?: any[];
  isStreaming?: boolean;
}) {
  if (role === 'user') {
    return (
      <div className="mb-6 flex justify-end animate-fade-in-up">
        <div className="flex items-start gap-3 max-w-[80%]">
          <div className="rounded-2xl rounded-br-md bg-primary px-4 py-3 text-sm text-primary-foreground shadow-soft">
            {content}
          </div>
          <Avatar className="h-8 w-8 shrink-0">
            <AvatarFallback>SC</AvatarFallback>
          </Avatar>
        </div>
      </div>
    );
  }

  return (
    <div className="mb-6 flex justify-start animate-fade-in-up">
      <div className="flex items-start gap-3 max-w-[85%]">
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br from-indigo-500 to-indigo-600">
          <Sparkles className="h-4 w-4 text-white" />
        </div>
        <div className="flex-1">
          <div className="rounded-2xl rounded-bl-md border bg-card px-4 py-3 text-sm shadow-soft">
            <FormattedContent content={content} />
            {toolCalls && toolCalls.length > 0 && (
              <div className="mt-3 space-y-2">
                {toolCalls.map((call: any, i: number) => (
                  <div key={i} className="rounded-lg bg-muted/50 p-3 text-xs font-mono">
                    <div className="flex items-center gap-2 mb-1">
                      <span className="font-medium">{call.name}</span>
                      <Badge variant="secondary" className="text-[10px]">{call.status}</Badge>
                    </div>
                    <pre className="whitespace-pre-wrap text-muted-foreground">{JSON.stringify(call.arguments, null, 2)}</pre>
                  </div>
                ))}
              </div>
            )}
            {citations && citations.length > 0 && (
              <div className="mt-3 space-y-1">
                <div className="text-xs font-medium text-muted-foreground">Sources</div>
                {citations.map((cite: any, i: number) => (
                  <div key={i} className="text-xs text-muted-foreground flex items-center gap-1">
                    <span>[{i + 1}]</span>
                    <span>{cite.title}</span>
                    {cite.snippet && <span> — {cite.snippet.slice(0, 100)}...</span>}
                  </div>
                ))}
              </div>
            )}
          </div>
          {!isStreaming && (
            <div className="mt-2 flex items-center gap-1">
              <Button variant="ghost" size="icon" className="h-7 w-7">
                <Copy className="h-3.5 w-3.5 text-muted-foreground" />
              </Button>
              <Button variant="ghost" size="icon" className="h-7 w-7">
                <ThumbsUp className="h-3.5 w-3.5 text-muted-foreground" />
              </Button>
              <Button variant="ghost" size="icon" className="h-7 w-7">
                <ThumbsDown className="h-3.5 w-3.5 text-muted-foreground" />
              </Button>
              <Button variant="ghost" size="icon" className="h-7 w-7">
                <RotateCcw className="h-3.5 w-3.5 text-muted-foreground" />
              </Button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export { MessageBubble, FormattedContent };
