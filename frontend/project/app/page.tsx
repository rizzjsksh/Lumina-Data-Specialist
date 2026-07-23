'use client';

import * as React from 'react';
import Link from 'next/link';
import {
  ArrowRight,
  Play,
  Check,
  ChevronDown,
  Star,
  Sparkles,
  Brain,
  TrendingUp,
  ShieldCheck,
  Zap,
  Quote,
} from 'lucide-react';

import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from '@/components/ui/accordion';
import { SiteHeader } from '@/components/site-header';
import { SiteFooter } from '@/components/site-footer';
import { features, steps, testimonials, plans, faqs } from '@/lib/mock-data';

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-background">
      <SiteHeader />
      <main>
        <HeroSection />
        <TrustBar />
        <FeaturesSection />
        <HowItWorksSection />
        <TestimonialsSection />
        <PricingSection />
        <FAQSection />
        <CTASection />
      </main>
      <SiteFooter />
    </div>
  );
}

function HeroSection() {
  return (
    <section className="relative overflow-hidden pt-32 pb-20 md:pt-40 md:pb-28">
      {/* Background */}
      <div className="absolute inset-0 bg-grid [mask-image:radial-gradient(ellipse_at_center,black_30%,transparent_70%)] opacity-50" />
      <div className="absolute left-1/2 top-0 -z-10 h-[600px] w-[600px] -translate-x-1/2 rounded-full bg-gradient-to-br from-indigo-500/20 via-indigo-500/5 to-transparent blur-3xl" />
      <div className="absolute right-0 top-40 -z-10 h-[400px] w-[400px] rounded-full bg-gradient-to-br from-emerald-500/15 via-emerald-500/5 to-transparent blur-3xl" />

      <div className="mx-auto max-w-5xl px-4 text-center md:px-6">
        <div className="animate-fade-in-down flex justify-center">
          <Badge variant="secondary" className="gap-1.5 rounded-full border px-3 py-1 text-xs font-medium">
            <Sparkles className="h-3 w-3 text-indigo-500" />
            Introducing Lumina AI — Your AI Data Analyst
            <ArrowRight className="h-3 w-3 text-muted-foreground" />
          </Badge>
        </div>

        <h1 className="animate-fade-in-up mt-6 text-balance text-4xl font-bold tracking-tight md:text-6xl lg:text-7xl">
          Your AI Data Analyst That{' '}
          <span className="gradient-text">Thinks, Reasons,</span> and{' '}
          <span className="gradient-text">Delivers</span> Business Insights.
        </h1>

        <p className="animate-fade-in-up mx-auto mt-6 max-w-2xl text-balance text-lg text-muted-foreground md:text-xl">
          Connect your data, ask questions in plain English, and let AI analyze,
          visualize, explain, and recommend business actions.
        </p>

        <div className="animate-fade-in-up mt-10 flex flex-col items-center justify-center gap-3 sm:flex-row">
          <Button size="lg" asChild className="h-12 gap-2 text-base shadow-soft">
            <Link href="/register">
              Start Free Trial
              <ArrowRight className="h-4 w-4" />
            </Link>
          </Button>
          <Button size="lg" variant="outline" asChild className="h-12 gap-2 text-base">
            <Link href="/#how-it-works">
              <Play className="h-4 w-4" />
              Book Demo
            </Link>
          </Button>
        </div>

        <p className="animate-fade-in mt-4 text-sm text-muted-foreground">
          No credit card required · 14-day free trial · Cancel anytime
        </p>

        {/* Hero preview */}
        <div className="animate-fade-in-up mt-16 overflow-hidden rounded-2xl border shadow-soft">
          <div className="flex items-center gap-2 border-b bg-muted/50 px-4 py-3">
            <div className="flex gap-1.5">
              <span className="h-3 w-3 rounded-full bg-red-400" />
              <span className="h-3 w-3 rounded-full bg-amber-400" />
              <span className="h-3 w-3 rounded-full bg-emerald-400" />
            </div>
            <div className="ml-2 flex items-center gap-2 text-xs text-muted-foreground">
              <Sparkles className="h-3.5 w-3.5 text-indigo-500" />
              lumina.ai/chat
            </div>
          </div>
          <div className="bg-background p-4 text-left md:p-6">
            <div className="space-y-4">
              <div className="flex justify-end">
                <div className="max-w-md rounded-2xl rounded-br-md bg-indigo-500 px-4 py-2.5 text-sm text-white">
                  Why did revenue decrease this month?
                </div>
              </div>
              <div className="flex justify-start">
                <div className="max-w-2xl space-y-3">
                  <div className="flex items-center gap-2 text-xs text-muted-foreground">
                    <Brain className="h-3.5 w-3.5 text-indigo-500" />
                    Analysis complete
                  </div>
                  <div className="rounded-2xl rounded-bl-md border bg-muted/30 p-4 text-sm">
                    <p className="mb-2">
                      Revenue decreased <span className="font-semibold text-foreground">12.4%</span> this month, from $1.28M to $1.13M.
                    </p>
                    <p className="mb-3 text-muted-foreground">
                      Root cause: 3 enterprise accounts churned ($89K MRR), a seasonal dip (~6%), and lower mid-tier conversion.
                    </p>
                    <div className="flex flex-wrap gap-2">
                      <Badge variant="secondary" className="text-xs">Churn spike</Badge>
                      <Badge variant="secondary" className="text-xs">Seasonal trend</Badge>
                      <Badge variant="secondary" className="text-xs">Conversion drop</Badge>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

function TrustBar() {
  const companies = ['Northwind', 'Helix', 'Lattice', 'Vertex', 'Cobalt', 'Aurora'];
  return (
    <section className="border-y bg-muted/30 py-10">
      <div className="mx-auto max-w-7xl px-4 md:px-6">
        <p className="text-center text-sm font-medium text-muted-foreground">
          Trusted by data-driven teams at fast-growing companies
        </p>
        <div className="mt-6 flex flex-wrap items-center justify-center gap-x-10 gap-y-4 opacity-60">
          {companies.map((c) => (
            <span key={c} className="text-lg font-bold tracking-tight">{c}</span>
          ))}
        </div>
      </div>
    </section>
  );
}

function FeaturesSection() {
  return (
    <section id="features" className="py-24 md:py-32">
      <div className="mx-auto max-w-7xl px-4 md:px-6">
        <div className="mx-auto max-w-2xl text-center">
          <Badge variant="secondary" className="rounded-full px-3 py-1 text-xs">
            Features
          </Badge>
          <h2 className="mt-4 text-balance text-3xl font-bold tracking-tight md:text-4xl">
            Everything you need to turn data into decisions
          </h2>
          <p className="mt-4 text-balance text-muted-foreground md:text-lg">
            From AI reasoning to executive reports, Lumina handles the entire analytics workflow.
          </p>
        </div>

        <div className="mt-16 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {features.map((feature, i) => (
            <Card
              key={feature.title}
              className="group relative overflow-hidden border bg-card transition-all duration-300 hover:shadow-soft hover:-translate-y-0.5 animate-fade-in-up"
              style={{ animationDelay: `${i * 50}ms` }}
            >
              <CardHeader>
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-primary/10 text-primary transition-colors group-hover:bg-primary group-hover:text-primary-foreground">
                  <feature.icon className="h-5 w-5" />
                </div>
                <CardTitle className="mt-4 text-base font-semibold">{feature.title}</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-sm text-muted-foreground">{feature.description}</p>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    </section>
  );
}

function HowItWorksSection() {
  return (
    <section id="how-it-works" className="bg-muted/30 py-24 md:py-32">
      <div className="mx-auto max-w-7xl px-4 md:px-6">
        <div className="mx-auto max-w-2xl text-center">
          <Badge variant="secondary" className="rounded-full px-3 py-1 text-xs">
            How it Works
          </Badge>
          <h2 className="mt-4 text-balance text-3xl font-bold tracking-tight md:text-4xl">
            From question to insight in four steps
          </h2>
          <p className="mt-4 text-balance text-muted-foreground md:text-lg">
            No SQL, no dashboards to build, no waiting for analyst bandwidth.
          </p>
        </div>

        <div className="mt-16 grid gap-6 md:grid-cols-2 lg:grid-cols-4">
          {steps.map((step, i) => (
            <div key={step.number} className="relative">
              {i < steps.length - 1 && (
                <div className="absolute left-[calc(100%-1.5rem)] top-8 hidden h-px w-12 bg-gradient-to-r from-border to-transparent lg:block" />
              )}
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl border bg-background text-lg font-bold text-primary shadow-soft">
                {step.number}
              </div>
              <h3 className="mt-5 text-base font-semibold">{step.title}</h3>
              <p className="mt-2 text-sm text-muted-foreground">{step.description}</p>
            </div>
          ))}
        </div>

        {/* Feature highlights */}
        <div className="mt-20 grid gap-6 lg:grid-cols-3">
          <Card className="border bg-card">
            <CardHeader>
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-emerald-500/10 text-emerald-600">
                <ShieldCheck className="h-5 w-5" />
              </div>
              <CardTitle className="mt-3 text-base">Enterprise-Grade Security</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-muted-foreground">
                SOC 2 Type II compliant. Data encrypted in transit and at rest. SSO, RBAC, and audit logs.
              </p>
            </CardContent>
          </Card>
          <Card className="border bg-card">
            <CardHeader>
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-indigo-500/10 text-indigo-600">
                <Zap className="h-5 w-5" />
              </div>
              <CardTitle className="mt-3 text-base">Instant Answers</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-muted-foreground">
                Get insights in seconds, not weeks. Lumina runs queries directly in your warehouse.
              </p>
            </CardContent>
          </Card>
          <Card className="border bg-card">
            <CardHeader>
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-amber-500/10 text-amber-600">
                <TrendingUp className="h-5 w-5" />
              </div>
              <CardTitle className="mt-3 text-base">Always Improving</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-muted-foreground">
                Lumina learns from your data and feedback, getting smarter with every question.
              </p>
            </CardContent>
          </Card>
        </div>
      </div>
    </section>
  );
}

function TestimonialsSection() {
  return (
    <section className="py-24 md:py-32">
      <div className="mx-auto max-w-7xl px-4 md:px-6">
        <div className="mx-auto max-w-2xl text-center">
          <Badge variant="secondary" className="rounded-full px-3 py-1 text-xs">
            Testimonials
          </Badge>
          <h2 className="mt-4 text-balance text-3xl font-bold tracking-tight md:text-4xl">
            Loved by teams who trust their data
          </h2>
          <div className="mt-4 flex items-center justify-center gap-1">
            {[...Array(5)].map((_, i) => (
              <Star key={i} className="h-4 w-4 fill-amber-400 text-amber-400" />
            ))}
            <span className="ml-2 text-sm text-muted-foreground">4.9/5 from 500+ reviews</span>
          </div>
        </div>

        <div className="mt-16 grid gap-5 md:grid-cols-2 lg:grid-cols-3">
          {testimonials.map((t, i) => (
            <Card
              key={t.name}
              className="flex flex-col border bg-card animate-fade-in-up"
              style={{ animationDelay: `${i * 50}ms` }}
            >
              <CardContent className="flex flex-1 flex-col p-6">
                <Quote className="h-7 w-7 text-primary/20" />
                <p className="mt-3 flex-1 text-sm leading-relaxed text-foreground/90">
                  "{t.quote}"
                </p>
                <div className="mt-5 flex items-center gap-3 border-t pt-4">
                  <img
                    src={t.avatar}
                    alt={t.name}
                    className="h-10 w-10 rounded-full object-cover"
                  />
                  <div>
                    <div className="text-sm font-semibold">{t.name}</div>
                    <div className="text-xs text-muted-foreground">
                      {t.role} · {t.company}
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    </section>
  );
}

function PricingSection() {
  return (
    <section id="pricing" className="bg-muted/30 py-24 md:py-32">
      <div className="mx-auto max-w-7xl px-4 md:px-6">
        <div className="mx-auto max-w-2xl text-center">
          <Badge variant="secondary" className="rounded-full px-3 py-1 text-xs">
            Pricing
          </Badge>
          <h2 className="mt-4 text-balance text-3xl font-bold tracking-tight md:text-4xl">
            Simple, transparent pricing
          </h2>
          <p className="mt-4 text-balance text-muted-foreground md:text-lg">
            Start free. Upgrade when you need more. Cancel anytime.
          </p>
        </div>

        <div className="mx-auto mt-16 grid max-w-5xl gap-6 md:grid-cols-3">
          {plans.map((plan) => (
            <Card
              key={plan.name}
              className={cn(
                'relative flex flex-col border bg-card',
                plan.highlighted && 'border-primary shadow-glow md:scale-105'
              )}
            >
              {plan.highlighted && (
                <div className="absolute -top-3 left-1/2 -translate-x-1/2">
                  <Badge className="rounded-full px-3 py-1 text-xs">Most Popular</Badge>
                </div>
              )}
              <CardHeader>
                <CardTitle className="text-lg">{plan.name}</CardTitle>
                <CardDescription className="text-sm">{plan.description}</CardDescription>
                <div className="mt-4 flex items-baseline gap-1">
                  <span className="text-4xl font-bold tracking-tight">{plan.price}</span>
                  <span className="text-sm text-muted-foreground">{plan.period}</span>
                </div>
              </CardHeader>
              <CardContent className="flex flex-1 flex-col">
                <ul className="flex-1 space-y-3">
                  {plan.features.map((f) => (
                    <li key={f} className="flex items-start gap-2 text-sm">
                      <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-500" />
                      <span className="text-muted-foreground">{f}</span>
                    </li>
                  ))}
                </ul>
                <Button
                  className="mt-6 w-full"
                  variant={plan.highlighted ? 'default' : 'outline'}
                  asChild
                >
                  <Link href="/register">{plan.cta}</Link>
                </Button>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    </section>
  );
}

function FAQSection() {
  return (
    <section id="faq" className="py-24 md:py-32">
      <div className="mx-auto max-w-3xl px-4 md:px-6">
        <div className="text-center">
          <Badge variant="secondary" className="rounded-full px-3 py-1 text-xs">
            FAQ
          </Badge>
          <h2 className="mt-4 text-balance text-3xl font-bold tracking-tight md:text-4xl">
            Frequently asked questions
          </h2>
          <p className="mt-4 text-muted-foreground md:text-lg">
            Everything you need to know about Lumina.
          </p>
        </div>

        <Accordion type="single" collapsible className="mt-12">
          {faqs.map((faq, i) => (
            <AccordionItem key={i} value={`item-${i}`}>
              <AccordionTrigger className="text-left text-base font-medium">
                {faq.question}
              </AccordionTrigger>
              <AccordionContent className="text-sm text-muted-foreground leading-relaxed">
                {faq.answer}
              </AccordionContent>
            </AccordionItem>
          ))}
        </Accordion>
      </div>
    </section>
  );
}

function CTASection() {
  return (
    <section className="px-4 py-24 md:px-6 md:py-32">
      <div className="relative mx-auto max-w-5xl overflow-hidden rounded-3xl border bg-gradient-to-br from-indigo-500 to-indigo-700 px-6 py-16 text-center md:px-12 md:py-20">
        <div className="absolute inset-0 bg-grid opacity-10" />
        <div className="absolute -right-20 -top-20 h-64 w-64 rounded-full bg-emerald-400/20 blur-3xl" />
        <div className="relative">
          <h2 className="text-balance text-3xl font-bold tracking-tight text-white md:text-4xl">
            Ready to let AI analyze your data?
          </h2>
          <p className="mx-auto mt-4 max-w-xl text-balance text-indigo-100 md:text-lg">
            Start your free 14-day trial today. No credit card required.
          </p>
          <div className="mt-8 flex flex-col items-center justify-center gap-3 sm:flex-row">
            <Button size="lg" variant="secondary" asChild className="h-12 gap-2 text-base">
              <Link href="/register">
                Start Free Trial
                <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
            <Button size="lg" variant="outline" asChild className="h-12 gap-2 border-white/30 bg-transparent text-white hover:bg-white/10 hover:text-white">
              <Link href="/#pricing">Book Demo</Link>
            </Button>
          </div>
        </div>
      </div>
    </section>
  );
}
