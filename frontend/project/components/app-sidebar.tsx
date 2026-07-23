'use client';

import * as React from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import {
  MessageSquare,
  LayoutDashboard,
  FileText,
  Database,
  FolderOpen,
  Terminal,
  Lightbulb,
  Workflow,
  CalendarClock,
  Users,
  Key,
  Blocks,
  Settings,
  ChevronDown,
  Sparkles,
  HardDrive,
  type LucideIcon,
} from 'lucide-react';

import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { Progress } from '@/components/ui/progress';

const iconMap: Record<string, LucideIcon> = {
  MessageSquare,
  LayoutDashboard,
  FileText,
  Database,
  FolderOpen,
  Terminal,
  Lightbulb,
  Workflow,
  CalendarClock,
  Users,
  Key,
  Blocks,
  Settings,
};

const navItems = [
  { label: 'Chat', href: '/app/chat', icon: 'MessageSquare' },
  { label: 'Dashboards', href: '/app/dashboards', icon: 'LayoutDashboard' },
  { label: 'Reports', href: '/app/reports', icon: 'FileText' },
  { label: 'Data Sources', href: '/app/data-sources', icon: 'Database' },
  { label: 'Files', href: '/app/files', icon: 'FolderOpen' },
  { label: 'SQL Workspace', href: '/app/sql', icon: 'Terminal' },
  { label: 'Insights', href: '/app/insights', icon: 'Lightbulb' },
  { label: 'Automations', href: '/app/automations', icon: 'Workflow' },
  { label: 'Scheduled Reports', href: '/app/scheduled', icon: 'CalendarClock' },
  { label: 'Team', href: '/app/team', icon: 'Users' },
  { label: 'API Keys', href: '/app/api-keys', icon: 'Key' },
  { label: 'Integrations', href: '/app/integrations', icon: 'Blocks' },
  { label: 'Settings', href: '/app/settings', icon: 'Settings' },
];

const workspaces = [
  { name: 'Northwind Commerce', plan: 'Growth' },
  { name: 'Helix Manufacturing', plan: 'Enterprise' },
  { name: 'Personal', plan: 'Starter' },
];

export function AppSidebar() {
  const pathname = usePathname();

  return (
    <div className="flex h-full flex-col">
      {/* Logo */}
      <div className="flex h-16 items-center gap-2.5 px-5 border-b">
        <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-indigo-600 shadow-sm">
          <Sparkles className="h-5 w-5 text-white" />
        </div>
        <div className="flex flex-col">
          <span className="text-sm font-semibold tracking-tight">Lumina</span>
          <span className="text-[10px] text-muted-foreground -mt-0.5">AI Data Analyst</span>
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 overflow-y-auto scrollbar-thin px-3 py-4">
        <div className="space-y-0.5">
          {navItems.map((item) => {
            const Icon = iconMap[item.icon];
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  'group flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-all',
                  active
                    ? 'bg-primary/10 text-primary'
                    : 'text-muted-foreground hover:bg-muted hover:text-foreground'
                )}
              >
                <Icon className={cn('h-4 w-4 shrink-0', active && 'text-primary')} />
                <span className="truncate">{item.label}</span>
                {active && (
                  <span className="ml-auto h-1.5 w-1.5 rounded-full bg-primary" />
                )}
              </Link>
            );
          })}
        </div>
      </nav>

      {/* Bottom section */}
      <div className="border-t p-3 space-y-3">
        {/* Storage usage */}
        <div className="rounded-lg bg-muted/50 p-3">
          <div className="flex items-center gap-2 mb-2">
            <HardDrive className="h-3.5 w-3.5 text-muted-foreground" />
            <span className="text-xs font-medium text-muted-foreground">Storage</span>
          </div>
          <Progress value={68} className="h-1.5 mb-1.5" />
          <div className="flex items-center justify-between text-[11px] text-muted-foreground">
            <span>6.8 GB of 10 GB</span>
            <button className="font-medium text-primary hover:underline">Upgrade</button>
          </div>
        </div>

        {/* Workspace switcher */}
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <button className="flex w-full items-center gap-2.5 rounded-lg px-2 py-2 text-sm hover:bg-muted transition-colors">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-emerald-500 to-emerald-600 text-white text-xs font-bold">
                NC
              </div>
              <div className="flex-1 text-left min-w-0">
                <div className="truncate text-xs font-semibold">Northwind Commerce</div>
                <div className="truncate text-[10px] text-muted-foreground">Growth Plan</div>
              </div>
              <ChevronDown className="h-3.5 w-3.5 text-muted-foreground" />
            </button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-56" side="top">
            <DropdownMenuLabel>Workspaces</DropdownMenuLabel>
            <DropdownMenuSeparator />
            {workspaces.map((ws) => (
              <DropdownMenuItem key={ws.name} className="flex items-center gap-2">
                <div className="flex h-6 w-6 items-center justify-center rounded bg-primary/10 text-[10px] font-bold text-primary">
                  {ws.name.charAt(0)}
                </div>
                <div className="flex flex-col">
                  <span className="text-xs font-medium">{ws.name}</span>
                  <span className="text-[10px] text-muted-foreground">{ws.plan}</span>
                </div>
              </DropdownMenuItem>
            ))}
            <DropdownMenuSeparator />
            <DropdownMenuItem>
              <span className="text-xs">+ New Workspace</span>
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>

        {/* User profile */}
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <button className="flex w-full items-center gap-2.5 rounded-lg px-2 py-1.5 text-sm hover:bg-muted transition-colors">
              <Avatar className="h-8 w-8">
                <AvatarImage src="https://images.pexels.com/photos/774909/pexels-photo-774909.jpeg?auto=compress&cs=tinysrgb&w=200" />
                <AvatarFallback>SC</AvatarFallback>
              </Avatar>
              <div className="flex-1 text-left min-w-0">
                <div className="truncate text-xs font-semibold">Sarah Chen</div>
                <div className="truncate text-[10px] text-muted-foreground">sarah@northwind.com</div>
              </div>
              <ChevronDown className="h-3.5 w-3.5 text-muted-foreground" />
            </button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-56" side="top">
            <DropdownMenuLabel>My Account</DropdownMenuLabel>
            <DropdownMenuSeparator />
            <DropdownMenuItem>Profile</DropdownMenuItem>
            <DropdownMenuItem>Settings</DropdownMenuItem>
            <DropdownMenuItem>Billing</DropdownMenuItem>
            <DropdownMenuSeparator />
            <DropdownMenuItem asChild>
              <Link href="/">Sign out</Link>
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
    </div>
  );
}
