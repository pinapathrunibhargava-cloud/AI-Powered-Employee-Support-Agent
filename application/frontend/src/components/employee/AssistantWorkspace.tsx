import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type FormEvent,
  type KeyboardEvent,
} from 'react';
import {
  Bot,
  Check,
  FilePlus2,
  Loader2,
  Plus,
  Send,
  ShieldCheck,
  Sparkles,
  Wrench,
  X,
} from 'lucide-react';
import { SourceCitationList } from './SourceCitationList';
import { AlertBanner } from '@/components/ui/AlertBanner';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Textarea } from '@/components/ui/Textarea';
import { cn, formatTime, parseUtcDate } from '@/lib/utils';
import type { ChatMessage, Conversation, SuggestedQuestion } from '@/types';

interface AssistantWorkspaceProps {
  userName: string;
  activeConversation: Conversation | null;
  suggestedQuestions: SuggestedQuestion[];
  isSending: boolean;
  isCreatingConversation?: boolean;
  isLoadingMessages?: boolean;
  confirmingDraftId?: string | null;
  draftErrors?: Record<string, string>;
  errorMessage: string | null;
  statusMessage?: string | null;
  canRetryLastMessage?: boolean;
  isDemoPreview?: boolean;
  onDismissError: () => void;
  onDismissStatus?: () => void;
  onRetryLastMessage?: () => void;
  onOpenTickets?: () => void;
  onNewConversation: () => void;
  onSendMessage: (message: string) => void;
  onConfirmDraft: (messageId: string, draftId: string, confirmed: boolean) => void;
}

function renderFormattedText(content: string) {
  const lines = content.split('\n');
  return lines.map((line, index) => {
    const parts = line.split(/(\*\*.*?\*\*|`.*?`)/g);
    const renderedLine = parts.map((part, partIdx) => {
      if (part.startsWith('**') && part.endsWith('**')) {
        return (
          <strong key={partIdx} className="font-semibold text-slate-900">
            {part.slice(2, -2)}
          </strong>
        );
      }
      if (part.startsWith('`') && part.endsWith('`')) {
        return (
          <code
            key={partIdx}
            className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[12px] text-indigo-700"
          >
            {part.slice(1, -1)}
          </code>
        );
      }
      return <span key={partIdx}>{part}</span>;
    });

    if (line.trim() === '') {
      return <div key={index} className="h-2" />;
    }

    return (
      <p key={index} className="leading-relaxed">
        {renderedLine}
      </p>
    );
  });
}

const COMPOSER_MIN_HEIGHT_PX = 48;
const COMPOSER_MAX_HEIGHT_MIN_PX = 140;
const COMPOSER_MAX_HEIGHT_CAP_PX = 220;

function getComposerMaxHeight(): number {
  if (typeof window === 'undefined' || !window.innerHeight) {
    return COMPOSER_MAX_HEIGHT_CAP_PX;
  }
  return Math.min(
    COMPOSER_MAX_HEIGHT_CAP_PX,
    Math.max(COMPOSER_MAX_HEIGHT_MIN_PX, Math.round(window.innerHeight * 0.28))
  );
}

export function AssistantWorkspace({
  userName,
  activeConversation,
  suggestedQuestions,
  isSending,
  isCreatingConversation = false,
  isLoadingMessages = false,
  confirmingDraftId = null,
  draftErrors = {},
  errorMessage,
  statusMessage = null,
  canRetryLastMessage = false,
  isDemoPreview = false,
  onDismissError,
  onDismissStatus,
  onRetryLastMessage,
  onOpenTickets,
  onNewConversation,
  onSendMessage,
  onConfirmDraft,
}: AssistantWorkspaceProps) {
  const [inputValue, setInputValue] = useState('');
  const messagesEndRef = useRef<HTMLDivElement | null>(null);
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);
  const messages = activeConversation?.messages ?? [];

  const syncTextareaHeight = useCallback(() => {
    const el = textareaRef.current;
    if (!el) return;

    if (!el.value) {
      el.style.height = `${COMPOSER_MIN_HEIGHT_PX}px`;
      el.style.overflowY = 'hidden';
      return;
    }

    el.style.height = 'auto';
    const maxHeight = getComposerMaxHeight();
    const measuredHeight = Math.max(COMPOSER_MIN_HEIGHT_PX, el.scrollHeight);

    if (measuredHeight > maxHeight) {
      el.style.height = `${maxHeight}px`;
      el.style.overflowY = 'auto';
    } else {
      el.style.height = `${measuredHeight}px`;
      el.style.overflowY = 'hidden';
    }
  }, []);

  useEffect(() => {
    syncTextareaHeight();
  }, [inputValue, syncTextareaHeight]);

  useEffect(() => {
    window.addEventListener('resize', syncTextareaHeight);
    return () => window.removeEventListener('resize', syncTextareaHeight);
  }, [syncTextareaHeight]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages.length, isSending]);

  function submitCurrentInput() {
    const trimmed = inputValue.trim();
    if (!trimmed || isSending) return;
    onSendMessage(trimmed);
    setInputValue('');
  }

  function handleFormSubmit(event: FormEvent) {
    event.preventDefault();
    submitCurrentInput();
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      submitCurrentInput();
    }
  }

  return (
    <section
      aria-label="AI Support Assistant"
      className="flex h-[calc(100dvh-7.5rem)] min-h-[420px] max-h-[760px] flex-col overflow-hidden rounded-2xl border border-slate-200/90 bg-white shadow-card xl:h-full xl:max-h-none xl:min-h-0"
    >
      {/* Assistant Sub-Header */}
      <div className="flex shrink-0 flex-wrap items-center justify-between gap-3 border-b border-slate-200/80 px-5 py-3.5">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-navy-900 to-indigo-600 text-white shadow-sm">
            <Bot className="h-4 w-4" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="font-display text-sm font-bold text-slate-900">
                {activeConversation?.title || 'New Support Conversation'}
              </h2>
              <Badge variant="default" className="hidden sm:inline-flex">
                <ShieldCheck className="h-3 w-3" />
                <span>RAG Grounded</span>
              </Badge>
            </div>
            <p className="text-xs text-slate-500">
              Ask about company policies, technical guides, onboarding, or self-service leave &amp; HR ticket actions
            </p>
          </div>
        </div>

        <Button
          type="button"
          variant="outline"
          size="sm"
          disabled={isCreatingConversation}
          onClick={onNewConversation}
        >
          {isCreatingConversation ? (
            <Loader2 className="h-3.5 w-3.5 animate-spin" />
          ) : (
            <Plus className="h-3.5 w-3.5" />
          )}
          <span>New Conversation</span>
        </Button>
      </div>

      {/* Chat Messages / Welcome Area */}
      <div
        data-testid="assistant-messages-container"
        className="min-h-0 flex-1 overflow-y-auto px-4 py-5 sm:px-6 custom-scrollbar"
      >
        {statusMessage ? (
          <div className="mb-4">
            <AlertBanner
              variant="success"
              message={statusMessage}
              onDismiss={onDismissStatus}
            />
          </div>
        ) : null}

        {errorMessage ? (
          <div className="mb-4 space-y-2">
            <AlertBanner
              variant="error"
              title="Unable to process request"
              message={errorMessage}
              onDismiss={onDismissError}
            />
            {canRetryLastMessage && onRetryLastMessage ? (
              <div className="flex justify-end">
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  disabled={isSending}
                  onClick={onRetryLastMessage}
                  className="bg-white text-xs"
                >
                  Retry Last Question
                </Button>
              </div>
            ) : null}
          </div>
        ) : null}

        {isLoadingMessages && messages.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-12 text-center">
            <Loader2 className="h-6 w-6 animate-spin text-indigo-600" />
            <p className="mt-2.5 text-xs font-medium text-slate-600">
              Loading conversation history...
            </p>
          </div>
        ) : messages.length === 0 ? (
          <div className="mx-auto flex max-w-2xl flex-col items-center py-4 text-center">
            <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-indigo-50 text-indigo-600 ring-1 ring-indigo-100">
              <Sparkles className="h-6 w-6" />
            </div>
            <h3 className="font-display text-xl font-bold text-slate-900">
              Welcome back, {userName.split(' ')[0]}
            </h3>
            <p className="mt-2 max-w-lg text-sm leading-relaxed text-slate-600">
              I retrieve verified answers from approved organizational documents with source
              citations and assist with authorized leave and HR ticket workflows.
            </p>

            {/* Suggested Questions */}
            <div className="mt-6 w-full text-left">
              <p className="mb-3 text-xs font-semibold uppercase tracking-wider text-slate-500">
                Suggested Questions &amp; Actions
              </p>
              <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
                {suggestedQuestions.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    disabled={isSending}
                    onClick={() => onSendMessage(item.prompt)}
                    className="group flex flex-col items-start rounded-xl border border-slate-200 bg-slate-50/60 p-3.5 text-left transition-all hover:border-indigo-300 hover:bg-indigo-50/40 hover:shadow-xs disabled:opacity-50"
                  >
                    <Badge
                      variant={item.domain === 'Self-Service' ? 'default' : 'info'}
                      className="mb-2 text-[10px]"
                    >
                      {item.domain}
                    </Badge>
                    <span className="text-xs font-semibold text-slate-900 group-hover:text-indigo-700">
                      {item.prompt}
                    </span>
                    <span className="mt-1 text-[11px] text-slate-500">
                      {item.description}
                    </span>
                  </button>
                ))}
              </div>
            </div>
          </div>
        ) : (
          <div className="mx-auto max-w-3xl space-y-5">
            {messages.map((message: ChatMessage) => {
              const isUser = message.role === 'user';

              return (
                <div
                  key={message.id}
                  className={cn(
                    'flex gap-3',
                    isUser ? 'justify-end' : 'justify-start'
                  )}
                >
                  {!isUser ? (
                    <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-navy-900 text-white">
                      <Bot className="h-4 w-4" />
                    </div>
                  ) : null}

                  <div
                    className={cn(
                      'max-w-[88%] sm:max-w-[82%]',
                      isUser ? 'order-1' : 'order-2 flex-1'
                    )}
                  >
                    <div
                      className={cn(
                        'rounded-2xl px-4 py-3 text-sm',
                        isUser
                          ? 'rounded-tr-sm bg-gradient-to-br from-navy-900 to-indigo-800 text-white shadow-sm'
                          : message.isFallbackNotice
                          ? 'rounded-tl-sm border border-amber-200 bg-amber-50/60 text-slate-800'
                          : 'rounded-tl-sm border border-slate-200 bg-white text-slate-700 shadow-xs'
                      )}
                    >
                      {message.toolExecution ? (
                        <div className="mb-2.5 flex items-center gap-1.5 rounded-lg border border-indigo-100 bg-indigo-50/70 px-2.5 py-1.5 text-[11px] font-medium text-indigo-800">
                          <Wrench className="h-3.5 w-3.5 shrink-0" />
                          <span className="font-mono">{message.toolExecution.toolName}</span>
                          <span className="text-indigo-400">·</span>
                          <span>{message.toolExecution.summary}</span>
                        </div>
                      ) : null}

                      <div className={cn('space-y-1', isUser ? 'text-white' : 'text-slate-700')}>
                        {isUser ? (
                          <p className="whitespace-pre-wrap break-words leading-relaxed">
                            {message.content}
                          </p>
                        ) : (
                          renderFormattedText(message.content)
                        )}
                      </div>

                      {/* Confirmation Draft Card (Leave Request / HR Ticket) */}
                      {message.confirmationDraft ? (() => {
                        const draft = message.confirmationDraft;
                        const isConfirmingThis = confirmingDraftId === draft.id;
                        const cardError = draftErrors[draft.id];
                        const parsedExpiry = draft.expiresAt
                          ? parseUtcDate(draft.expiresAt)
                          : null;
                        const isExpiredByTime = Boolean(
                          draft.status === 'pending' &&
                            parsedExpiry &&
                            !Number.isNaN(parsedExpiry.getTime()) &&
                            parsedExpiry.getTime() <= Date.now()
                        );
                        const effectiveStatus = isExpiredByTime ? 'expired' : draft.status;

                        return (
                          <div className="mt-3 rounded-xl border border-indigo-200 bg-indigo-50/40 p-3.5">
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <div>
                                <p className="text-xs font-bold text-slate-900">
                                  {draft.title}
                                </p>
                                {draft.expiresAt && effectiveStatus === 'pending' ? (
                                  <p className="mt-0.5 text-[11px] text-slate-500">
                                    Expires at {formatTime(draft.expiresAt)}
                                  </p>
                                ) : null}
                              </div>
                              <Badge
                                variant={
                                  effectiveStatus === 'confirmed'
                                    ? 'success'
                                    : effectiveStatus === 'expired' || effectiveStatus === 'failed'
                                    ? 'danger'
                                    : effectiveStatus === 'cancelled'
                                    ? 'neutral'
                                    : 'warning'
                                }
                              >
                                {effectiveStatus === 'pending'
                                  ? 'Awaiting Confirmation'
                                  : effectiveStatus === 'confirmed'
                                  ? 'Confirmed'
                                  : effectiveStatus === 'expired'
                                  ? 'Expired'
                                  : effectiveStatus === 'failed'
                                  ? 'Failed'
                                  : 'Cancelled'}
                              </Badge>
                            </div>

                            <dl className="mt-2.5 grid grid-cols-1 gap-x-4 gap-y-1.5 text-xs sm:grid-cols-2">
                              {draft.fields.map((field) => (
                                <div key={field.label}>
                                  <dt className="text-[11px] font-medium text-slate-500">
                                    {field.label}
                                  </dt>
                                  <dd className="font-medium text-slate-900">{field.value}</dd>
                                </div>
                              ))}
                            </dl>

                            {draft.createdRecordId ? (
                              <p className="mt-2.5 text-[11px] font-semibold text-emerald-700">
                                Reference ID: {draft.createdRecordId}
                              </p>
                            ) : null}

                            {cardError ? (
                              <div className="mt-2.5 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-[11px] text-rose-700">
                                {cardError}
                              </div>
                            ) : null}

                            {effectiveStatus === 'pending' ? (
                              <div className="mt-3 flex flex-wrap gap-2 border-t border-indigo-100 pt-3">
                                <Button
                                  type="button"
                                  size="sm"
                                  disabled={isConfirmingThis}
                                  onClick={() =>
                                    onConfirmDraft(message.id, draft.id, true)
                                  }
                                >
                                  {isConfirmingThis ? (
                                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                                  ) : (
                                    <Check className="h-3.5 w-3.5" />
                                  )}
                                  <span>
                                    {isConfirmingThis ? 'Submitting...' : 'Confirm & Submit'}
                                  </span>
                                </Button>
                                <Button
                                  type="button"
                                  variant="outline"
                                  size="sm"
                                  disabled={isConfirmingThis}
                                  onClick={() =>
                                    onConfirmDraft(message.id, draft.id, false)
                                  }
                                >
                                  <X className="h-3.5 w-3.5" />
                                  <span>Cancel</span>
                                </Button>
                              </div>
                            ) : null}
                          </div>
                        );
                      })() : null}

                      {/* Fallback HR Ticket Offer */}
                      {message.isFallbackNotice ? (
                        <div className="mt-3">
                          <Button
                            type="button"
                            size="sm"
                            variant="outline"
                            onClick={() => {
                              if (!isDemoPreview && onOpenTickets) {
                                onOpenTickets();
                                return;
                              }
                              onSendMessage('Create an HR support ticket for human assistance');
                            }}
                            className="bg-white"
                          >
                            <FilePlus2 className="h-3.5 w-3.5 text-indigo-600" />
                            <span>
                              {isDemoPreview
                                ? 'Create HR Support Ticket'
                                : 'Open HR Support Tickets'}
                            </span>
                          </Button>
                        </div>
                      ) : null}

                      {/* Source Citations */}
                      {message.citations && message.citations.length > 0 ? (
                        <SourceCitationList citations={message.citations} />
                      ) : null}
                    </div>

                    <p
                      className={cn(
                        'mt-1 text-[10px] text-slate-400',
                        isUser ? 'text-right' : 'text-left'
                      )}
                    >
                      {formatTime(message.timestamp)}
                    </p>
                  </div>
                </div>
              );
            })}

            {isSending ? (
              <div className="flex items-start gap-3">
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-navy-900 text-white">
                  <Bot className="h-4 w-4" />
                </div>
                <div className="flex items-center gap-2.5 rounded-2xl rounded-tl-sm border border-slate-200 bg-slate-50 px-4 py-3 text-xs font-medium text-slate-600">
                  <Loader2 className="h-4 w-4 animate-spin text-indigo-600" />
                  <span>Searching company knowledge base and preparing response...</span>
                </div>
              </div>
            ) : null}

            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      {/* Message Input Area */}
      <form
        data-testid="assistant-composer-form"
        onSubmit={handleFormSubmit}
        className="shrink-0 border-t border-slate-200/80 bg-slate-50/70 p-3.5 sm:px-5"
      >
        <div className="flex items-end gap-2.5">
          <div className="min-w-0 flex-1">
            <label htmlFor="assistant-message-input" className="sr-only">
              Ask the AI Employee Support Assistant
            </label>
            <Textarea
              ref={textareaRef}
              id="assistant-message-input"
              rows={1}
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onKeyDown={handleKeyDown}
              disabled={isSending}
              placeholder={
                isDemoPreview
                  ? 'Ask about leave policies, IT setup, onboarding, or request leave / HR ticket assistance...'
                  : 'Ask a question about company policies, leave rules, IT setup, or onboarding...'
              }
              style={{ height: `${COMPOSER_MIN_HEIGHT_PX}px`, overflowY: 'hidden' }}
              className="min-h-[48px] max-h-[28dvh] resize-none overflow-x-hidden bg-white leading-relaxed"
            />
          </div>
          <Button
            type="submit"
            disabled={isSending || !inputValue.trim()}
            className="h-11 shrink-0 px-4"
            aria-label="Send message"
          >
            {isSending ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Send className="h-4 w-4" />
            )}
            <span className="hidden sm:inline">Send</span>
          </Button>
        </div>
        <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500">
          <span>
            Press <kbd className="rounded border border-slate-300 bg-white px-1 py-0.5 text-[10px]">Enter</kbd> to send ·{' '}
            <kbd className="rounded border border-slate-300 bg-white px-1 py-0.5 text-[10px]">Shift + Enter</kbd> for new line
          </span>
          <span>Leave requests &amp; HR tickets always require your explicit confirmation</span>
        </div>
      </form>
    </section>
  );
}
