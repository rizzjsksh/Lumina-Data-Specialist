import Link from 'next/link';
import { Sparkles, Twitter, Github, Linkedin } from 'lucide-react';

const footerLinks = {
  Product: [
    { label: 'Features', href: '/#features' },
    { label: 'Pricing', href: '/#pricing' },
    { label: 'Integrations', href: '/app/integrations' },
    { label: 'API Docs', href: '/app/api-keys' },
    { label: 'Changelog', href: '/#' },
  ],
  Company: [
    { label: 'About', href: '/#' },
    { label: 'Blog', href: '/#' },
    { label: 'Careers', href: '/#' },
    { label: 'Press', href: '/#' },
    { label: 'Contact', href: '/#' },
  ],
  Resources: [
    { label: 'Documentation', href: '/#' },
    { label: 'Help Center', href: '/#' },
    { label: 'Community', href: '/#' },
    { label: 'Webinars', href: '/#' },
    { label: 'Security', href: '/#' },
  ],
  Legal: [
    { label: 'Privacy', href: '/#' },
    { label: 'Terms', href: '/#' },
    { label: 'Cookies', href: '/#' },
    { label: 'DPA', href: '/#' },
    { label: 'SOC 2', href: '/#' },
  ],
};

export function SiteFooter() {
  return (
    <footer className="border-t bg-background">
      <div className="mx-auto max-w-7xl px-4 py-16 md:px-6">
        <div className="grid grid-cols-2 gap-8 md:grid-cols-6">
          {/* Brand */}
          <div className="col-span-2">
            <Link href="/" className="flex items-center gap-2.5">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-indigo-600 shadow-sm">
                <Sparkles className="h-5 w-5 text-white" />
              </div>
              <div className="flex flex-col">
                <span className="text-sm font-semibold tracking-tight">Lumina</span>
                <span className="text-[10px] text-muted-foreground -mt-0.5">AI Data Analyst</span>
              </div>
            </Link>
            <p className="mt-4 max-w-xs text-sm text-muted-foreground">
              Your AI data analyst that thinks, reasons, and delivers business insights.
            </p>
            <div className="mt-6 flex items-center gap-3">
              <Link href="/#" className="flex h-9 w-9 items-center justify-center rounded-lg border text-muted-foreground transition-colors hover:text-foreground">
                <Twitter className="h-4 w-4" />
              </Link>
              <Link href="/#" className="flex h-9 w-9 items-center justify-center rounded-lg border text-muted-foreground transition-colors hover:text-foreground">
                <Github className="h-4 w-4" />
              </Link>
              <Link href="/#" className="flex h-9 w-9 items-center justify-center rounded-lg border text-muted-foreground transition-colors hover:text-foreground">
                <Linkedin className="h-4 w-4" />
              </Link>
            </div>
          </div>

          {/* Link columns */}
          {Object.entries(footerLinks).map(([title, links]) => (
            <div key={title}>
              <h4 className="text-sm font-semibold">{title}</h4>
              <ul className="mt-4 space-y-3">
                {links.map((link) => (
                  <li key={link.label}>
                    <Link
                      href={link.href}
                      className="text-sm text-muted-foreground transition-colors hover:text-foreground"
                    >
                      {link.label}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>

        <div className="mt-12 flex flex-col items-center justify-between gap-4 border-t pt-8 md:flex-row">
          <p className="text-sm text-muted-foreground">
            © 2024 Lumina AI, Inc. All rights reserved.
          </p>
          <p className="text-sm text-muted-foreground">
            SOC 2 Type II · GDPR · HIPAA Ready
          </p>
        </div>
      </div>
    </footer>
  );
}
