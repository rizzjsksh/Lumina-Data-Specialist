'use client';

import { Sparkles } from 'lucide-react';

export function StreamingMessage({ currentStep }: { currentStep: number }) {
  const analysisSteps = [
    { label: 'Thinking' },
    { label: 'Planning' },
    { label: 'Running SQL' },
    { label: 'Analyzing' },
    { label: 'Generating Charts' },
    { label: 'Writing Report' },
    { label: 'Completed' },
  ];

  return (
    <div className="mb-6 flex justify-start animate-fade-in-up">
      <div className="flex items-start gap-3">
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br from-indigo-500 to-indigo-600">
          <Sparkles className="h-4 w-4 text-white" />
        </div>
        <div className="rounded-2xl rounded-bl-md border bg-card px-4 py-3 shadow-soft">
          <div className="flex items-center gap-2">
            <span className="typing-dot" />
            <span className="typing-dot" />
            <span className="typing-dot" />
            <span className="ml-2 text-xs text-muted-foreground">
              {analysisSteps[currentStep]?.label || 'Working...'}
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
