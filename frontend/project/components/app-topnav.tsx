'use client';

import * as React from 'react';
import { usePathname } from 'next/navigation';
import { Search, Bell, Menu, Sparkles, Command } from 'lucide-react';

import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import {
  Sheet,
  SheetContent,
  SheetTrigger,
} from '@/components/ui/sheet';
import { AppSidebar } from '@/components/app-sidebar';
import { ThemeToggle } from '@/components/theme-toggle';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';

const pageTitles: Record<string, { title: string; subtitle: string }> = {
  '/app/chat': { title: 'AI Chat', subtitle: 'Ask questions and get insights from your data' },
  '/app/dashboards': { title: 'Dashboards', subtitle: 'Visualize your key metrics in real time' },
  '/app/reports': { title: 'Reports', subtitle: 'Browse, search, and download generated reports' },
  '/app/data-sources': { title: 'Data Sources', subtitle: 'Connect and manage your data integrations' },
  '/app/files': { title: 'Files', subtitle: 'Upload and manage data files' },
  '/app/sql': { title: 'SQL Workspace', subtitle: 'Write, run, and save SQL queries' },
  '/app/insights': { title: 'Insights', subtitle: 'AI-detected patterns and anomalies in your data' },
  '/app/automations': { title: 'Automations', subtitle: 'Automate reports, alerts, and workflows' },
  '/app/scheduled': { title: 'Scheduled Reports', subtitle: 'Manage recurring report delivery' },
  '/app/team': { title: 'Team', subtitle: 'Manage members and permissions' },
  '/app/api-keys': { title: 'API Keys', subtitle: 'Manage API access tokens' },
  '/app/integrations': { title: 'Integrations', subtitle: 'Connect Lumina to your favorite tools' },
  '/app/settings': { title: 'Settings', subtitle: 'Manage your workspace and preferences' },
};

export function AppTopNav() {
  const pathname = usePathname();
  const [open, setOpen] = React.useState(false);
  const page = pageTitles[pathname] ?? { title: 'Lumina', subtitle: '' };

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center gap-3 border-b bg-background/80 px-4 backdrop-blur-xl md:px-6">
      {/* Mobile menu */}
      <Sheet open={open} onOpenChange={setOpen}>
        <SheetTrigger asChild>
          <Button variant="ghost" size="icon" className="md:hidden">
            <Menu className="h-5 w-5" />
          </Button>
        </SheetTrigger>
        <SheetContent side="left" className="w-72 p-0">
          <AppSidebar />
        </SheetContent>
      </Sheet>

      {/* Page title */}
      <div className="flex flex-col">
        <h1 className="text-base font-semibold tracking-tight">{page.title}</h1>
        <p className="hidden text-xs text-muted-foreground sm:block">{page.subtitle}</p>
      </div>

      {/* Search */}
      <div className="ml-auto flex items-center gap-2">
        <div className="relative hidden md:block">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            placeholder="Search..."
            className="h-9 w-56 pl-9 pr-12 text-sm"
          />
          <kbd className="pointer-events-none absolute right-2.5 top-1/2 -translate-y-1/2 select-none items-center gap-1 rounded border bg-muted px-1.5 py-0.5 text-[10px] font-medium text-muted-foreground">
            <Command className="h-2.5 w-2.5" />K
          </kbd>
        </div>

        {/* Notifications */}
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" size="icon" className="relative h-9 w-9">
              <Bell className="h-4 w-4" />
              <span className="absolute right-2 top-2 h-2 w-2 rounded-full bg-emerald-500 ring-2 ring-background" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-80">
            <DropdownMenuLabel>Notifications</DropdownMenuLabel>
            <DropdownMenuSeparator />
            <DropdownMenuItem className="flex flex-col items-start gap-1 py-2">
              <div className="flex items-center gap-2 text-xs font-semibold">
                <span className="h-2 w-2 rounded-full bg-red-500" />
                Enterprise churn spike detected
              </div>
              <span className="text-xs text-muted-foreground">3 enterprise accounts churned — $89K MRR lost</span>
              <span className="text-[10px] text-muted-foreground">2 hours ago</span>
            </DropdownMenuItem>
            <DropdownMenuItem className="flex flex-col items-start gap-1 py-2">
              <div className="flex items-center gap-2 text-xs font-semibold">
                <span className="h-2 w-2 rounded-full bg-amber-500" />
                Conversion rate dropped
              </div>
              <span className="text-xs text-muted-foreground">Free-to-paid conversion fell to 3.1%</span>
              <span className="text-[10px] text-muted-foreground">5 hours ago</span>
            </DropdownMenuItem>
            <DropdownMenuItem className="flex flex-col items-start gap-1 py-2">
              <div className="flex items-center gap-2 text-xs font-semibold">
                <span className="h-2 w-2 rounded-full bg-emerald-500" />
                Weekly report ready
              </div>
              <span className="text-xs text-muted-foreground">Revenue summary for Oct 7-13 is available</span>
              <span className="text-[10px] text-muted-foreground">1 day ago</span>
            </DropdownMenuItem>
            <DropdownMenuSeparator />
            <DropdownMenuItem className="justify-center text-xs font-medium text-primary">
              View all notifications
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>

        <ThemeToggle />

        {/* Upgrade button */}
        <Button size="sm" className="hidden h-9 gap-1.5 lg:flex" variant="default">
          <Sparkles className="h-3.5 w-3.5" />
          Upgrade
        </Button>
      </div>
    </header>
  );
}
