import { Loader2, Trash2, X } from 'lucide-react';
import { Button } from '@/components/ui/Button';

interface DeleteConversationModalProps {
  conversationTitle: string | null;
  isDeleting: boolean;
  errorMessage: string | null;
  onCancel: () => void;
  onConfirm: () => void;
}

export function DeleteConversationModal({
  conversationTitle,
  isDeleting,
  errorMessage,
  onCancel,
  onConfirm,
}: DeleteConversationModalProps) {
  if (!conversationTitle) {
    return null;
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-xs"
      role="presentation"
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="delete-conversation-dialog-title"
        aria-describedby="delete-conversation-dialog-description"
        className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-6 shadow-elevated"
      >
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-rose-50 text-rose-600 ring-1 ring-rose-100">
              <Trash2 className="h-5 w-5" />
            </div>
            <div>
              <h2
                id="delete-conversation-dialog-title"
                className="font-display text-base font-bold text-slate-900"
              >
                Delete Conversation
              </h2>
              <p className="text-xs text-slate-500">Permanent action</p>
            </div>
          </div>
          <button
            type="button"
            disabled={isDeleting}
            onClick={onCancel}
            aria-label="Close delete dialog"
            className="rounded-lg p-1 text-slate-400 transition-colors hover:bg-slate-100 hover:text-slate-600 disabled:opacity-50"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <p
          id="delete-conversation-dialog-description"
          className="mt-4 text-sm leading-relaxed text-slate-600"
        >
          Delete{' '}
          <span className="font-semibold text-slate-900">
            &ldquo;{conversationTitle}&rdquo;
          </span>
          ? Its chat history will be permanently deleted. Any submitted leave
          requests, HR tickets, or executed actions will remain preserved.
        </p>

        {errorMessage ? (
          <div
            role="alert"
            className="mt-3 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700"
          >
            {errorMessage}
          </div>
        ) : null}

        <div className="mt-6 flex flex-wrap justify-end gap-2.5">
          <Button
            type="button"
            variant="outline"
            size="sm"
            disabled={isDeleting}
            onClick={onCancel}
          >
            Cancel
          </Button>
          <Button
            type="button"
            variant="destructive"
            size="sm"
            disabled={isDeleting}
            onClick={onConfirm}
          >
            {isDeleting ? (
              <>
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
                <span>Deleting...</span>
              </>
            ) : (
              <span>Delete</span>
            )}
          </Button>
        </div>
      </div>
    </div>
  );
}
