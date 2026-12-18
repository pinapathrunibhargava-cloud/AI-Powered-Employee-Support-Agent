import { BookOpenCheck, Bot, ShieldCheck } from 'lucide-react';
import { BrandMark } from '@/components/layout/BrandMark';

const HIGHLIGHTS = [
  {
    icon: BookOpenCheck,
    title: 'Grounded Organizational Knowledge',
    description:
      'Retrieve verified answers across HR policies, IT guides, onboarding, and internal workflows with source citations.',
  },
  {
    icon: Bot,
    title: 'Controlled Self-Service Agent',
    description:
      'Check leave balances, prepare leave requests, and raise HR support tickets with explicit confirmation.',
  },
  {
    icon: ShieldCheck,
    title: 'Human-Supervised Governance',
    description:
      'Role-separated access ensures HR personnel retain full authority over leave approvals and ticket resolutions.',
  },
];

export function LoginVisualPanel() {
  return (
    <div className="relative hidden flex-col justify-between overflow-hidden bg-gradient-to-br from-navy-950 via-navy-900 to-indigo-950 p-10 text-white lg:flex lg:w-[50%] xl:w-[52%]">
      {/* Subtle architectural SVG background artwork */}
      <svg
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 h-full w-full opacity-25"
        viewBox="0 0 800 800"
        fill="none"
      >
        <defs>
          <pattern
            id="enterprise-grid"
            width="48"
            height="48"
            patternUnits="userSpaceOnUse"
          >
            <path
              d="M 48 0 L 0 0 0 48"
              stroke="rgba(148, 163, 184, 0.2)"
              strokeWidth="1"
            />
          </pattern>
          <radialGradient id="indigo-glow" cx="50%" cy="35%" r="55%">
            <stop offset="0%" stopColor="#6366F1" stopOpacity="0.45" />
            <stop offset="100%" stopColor="#071021" stopOpacity="0" />
          </radialGradient>
        </defs>
        <rect width="800" height="800" fill="url(#enterprise-grid)" />
        <rect width="800" height="800" fill="url(#indigo-glow)" />
        <circle cx="560" cy="210" r="190" stroke="rgba(147, 197, 253, 0.22)" strokeWidth="1.2" />
        <circle cx="560" cy="210" r="120" stroke="rgba(165, 180, 252, 0.25)" strokeWidth="1.2" />
        <path
          d="M120 620 C 260 520, 420 580, 660 440"
          stroke="rgba(96, 165, 250, 0.28)"
          strokeWidth="1.5"
        />
        <circle cx="260" cy="555" r="5" fill="#93C5FD" />
        <circle cx="485" cy="528" r="5" fill="#A5B4FC" />
        <circle cx="660" cy="440" r="6" fill="#60A5FA" />
      </svg>

      {/* Top Branding */}
      <div className="relative z-10">
        <BrandMark inverted />
      </div>

      {/* Main Enterprise Positioning */}
      <div className="relative z-10 my-auto max-w-lg py-8">
        <div className="inline-flex items-center gap-2 rounded-full border border-blue-400/25 bg-blue-400/10 px-3 py-1 text-xs font-medium text-blue-200">
          <span>AI-Powered Employee Support Agent</span>
        </div>
        <h2 className="mt-5 font-display text-3xl font-bold leading-tight tracking-tight text-white xl:text-4xl">
          Centralized company knowledge and guided employee support.
        </h2>
        <p className="mt-4 text-sm leading-relaxed text-slate-300">
          A unified enterprise portal connecting employees to verified organizational
          documentation and controlled HR self-service workflows.
        </p>

        <div className="mt-8 space-y-4">
          {HIGHLIGHTS.map((item) => {
            const Icon = item.icon;
            return (
              <div
                key={item.title}
                className="flex items-start gap-3.5 rounded-xl border border-white/10 bg-white/[0.04] p-4 backdrop-blur-xs"
              >
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-indigo-500/20 text-blue-200 ring-1 ring-indigo-400/30">
                  <Icon className="h-4 w-4" />
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-white">{item.title}</h3>
                  <p className="mt-0.5 text-xs leading-relaxed text-slate-300">
                    {item.description}
                  </p>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Footer note */}
      <div className="relative z-10 flex items-center justify-between border-t border-white/10 pt-5 text-xs text-slate-400">
        <span>Role-Based Enterprise Workspace</span>
        <span>Employee &amp; HR Access Only</span>
      </div>
    </div>
  );
}
