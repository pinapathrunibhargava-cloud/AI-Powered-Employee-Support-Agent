import { useRef, useState, type ChangeEvent, type DragEvent } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Database,
  Eye,
  FileText,
  Loader2,
  RefreshCw,
  RotateCcw,
  Search,
  Trash2,
  UploadCloud,
  X,
} from 'lucide-react';
import { AlertBanner } from '@/components/ui/AlertBanner';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/Card';
import { EmptyState } from '@/components/ui/EmptyState';
import { Input } from '@/components/ui/Input';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { cn, formatShortDate } from '@/lib/utils';
import { normalizeApiError } from '@/services/apiClient';
import type {
  KnowledgeDocument,
  KnowledgeDomain,
  RebuildIndexResponse,
  UploadKnowledgeDocumentPayload,
} from '@/types';

interface KnowledgeBasePanelProps {
  documents: KnowledgeDocument[];
  isLoading?: boolean;
  errorMessage?: string | null;
  onRefresh?: () => void;
  onUploadDocument: (
    payload: UploadKnowledgeDocumentPayload
  ) => Promise<KnowledgeDocument | void>;
  onDeleteDocument?: (documentId: string) => Promise<void>;
  onRetryDocument?: (documentId: string) => Promise<KnowledgeDocument | void>;
  onIndexDocument?: (documentId: string) => Promise<KnowledgeDocument | void>;
  onRebuildIndex?: () => Promise<RebuildIndexResponse | void>;
  onInspectDocument?: (documentId: string) => Promise<KnowledgeDocument>;
}

const UPLOAD_CATEGORIES: KnowledgeDomain[] = [
  'HR Policies',
  'Leave & Attendance',
  'Employee Onboarding',
  'Technical Support',
  'Internal Workflows',
  'Company Policies',
  'Tools & Applications',
  'General Information',
  'Other',
];

const ALLOWED_EXTENSIONS = ['.pdf', '.docx', '.md', '.txt'];
const MAX_FILE_BYTES = 15 * 1024 * 1024;

function inferFileFormat(doc: KnowledgeDocument): string {
  if (doc.fileFormat) return doc.fileFormat;
  const ext = (doc.originalFilename ?? doc.filename).split('.').pop()?.toUpperCase();
  if (ext === 'MD') return 'Markdown';
  return ext || 'FILE';
}

export function KnowledgeBasePanel({
  documents,
  isLoading = false,
  errorMessage = null,
  onRefresh,
  onUploadDocument,
  onDeleteDocument,
  onRetryDocument,
  onIndexDocument,
  onRebuildIndex,
  onInspectDocument,
}: KnowledgeBasePanelProps) {
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [documentTitle, setDocumentTitle] = useState('');
  const [selectedCategory, setSelectedCategory] =
    useState<KnowledgeDomain>('HR Policies');
  const [documentDescription, setDocumentDescription] = useState('');
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<number | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [uploadSuccess, setUploadSuccess] = useState<string | null>(null);

  const [searchQuery, setSearchQuery] = useState('');
  const [categoryFilter, setCategoryFilter] = useState<string>('All');
  const [actionError, setActionError] = useState<string | null>(null);
  const [actionSuccess, setActionSuccess] = useState<string | null>(null);

  const [confirmDeleteDoc, setConfirmDeleteDoc] =
    useState<KnowledgeDocument | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [retryingId, setRetryingId] = useState<string | null>(null);
  const [indexingId, setIndexingId] = useState<string | null>(null);
  const [isRebuildingIndex, setIsRebuildingIndex] = useState(false);

  const [inspectedDoc, setInspectedDoc] = useState<KnowledgeDocument | null>(null);
  const [isInspecting, setIsInspecting] = useState(false);

  const filterCategories = Array.from(
    new Set([...UPLOAD_CATEGORIES, ...documents.map((doc) => doc.category)])
  );

  function validateAndStageFile(file: File | undefined) {
    setUploadError(null);
    setUploadSuccess(null);
    if (!file) return;

    const lower = file.name.toLowerCase();
    const hasValidExt = ALLOWED_EXTENSIONS.some((ext) => lower.endsWith(ext));
    if (!hasValidExt) {
      setUploadError(
        'Unsupported file format. Please upload a PDF, DOCX, Markdown (.md), or TXT document.'
      );
      return;
    }

    if (file.size === 0) {
      setUploadError('The selected file is empty (0 bytes). Please choose a valid document.');
      return;
    }

    if (file.size > MAX_FILE_BYTES) {
      setUploadError('File exceeds the 15 MB upload limit.');
      return;
    }

    setSelectedFile(file);
    if (!documentTitle.trim()) {
      const derived = file.name
        .replace(/\.[^.]+$/, '')
        .replace(/[_-]+/g, ' ')
        .trim();
      setDocumentTitle(derived);
    }
  }

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    validateAndStageFile(event.target.files?.[0]);
  }

  function handleDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setIsDragging(false);
    validateAndStageFile(event.dataTransfer.files?.[0]);
  }

  async function handleUploadSubmit() {
    if (!selectedFile) {
      setUploadError('Please select a company policy or knowledge document to upload.');
      return;
    }

    setUploadError(null);
    setUploadSuccess(null);
    setActionError(null);
    setActionSuccess(null);
    setIsUploading(true);
    setUploadProgress(0);

    try {
      const result = await onUploadDocument({
        file: selectedFile,
        category: selectedCategory,
        title: documentTitle.trim() || undefined,
        description: documentDescription.trim() || undefined,
        onUploadProgress: (pct) => setUploadProgress(pct),
      });

      if (result && result.status === 'Failed') {
        setUploadError(
          result.processingError ||
            `"${selectedFile.name}" was saved, but text extraction failed.`
        );
      } else {
        const chunkMsg =
          result && result.chunkCount > 0
            ? ` and prepared ${result.chunkCount} chunks`
            : '';
        setUploadSuccess(
          `"${result?.title || selectedFile.name}" was processed under ${selectedCategory}${chunkMsg}.`
        );
      }

      setSelectedFile(null);
      setDocumentTitle('');
      setDocumentDescription('');
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    } catch (error) {
      const normalized = normalizeApiError(error);
      setUploadError(
        normalized.message ||
          'Unable to upload the selected document. Please try again.'
      );
    } finally {
      setIsUploading(false);
      setUploadProgress(null);
    }
  }

  async function handleConfirmDelete() {
    if (!confirmDeleteDoc || !onDeleteDocument) return;
    setActionError(null);
    setActionSuccess(null);
    setDeletingId(confirmDeleteDoc.id);
    try {
      await onDeleteDocument(confirmDeleteDoc.id);
      if (inspectedDoc?.id === confirmDeleteDoc.id) {
        setInspectedDoc(null);
      }
      setActionSuccess(
        `"${confirmDeleteDoc.title || confirmDeleteDoc.filename}" and its extracted chunks were deleted.`
      );
      setConfirmDeleteDoc(null);
    } catch (error) {
      setActionError(normalizeApiError(error).message);
    } finally {
      setDeletingId(null);
    }
  }

  async function handleRetry(doc: KnowledgeDocument) {
    if (!onRetryDocument) return;
    setActionError(null);
    setActionSuccess(null);
    setRetryingId(doc.id);
    try {
      const updated = await onRetryDocument(doc.id);
      if (updated && updated.status === 'Failed') {
        setActionError(
          updated.processingError || 'Reprocessing failed again. Inspect document details.'
        );
      } else {
        setActionSuccess(
          `"${doc.title || doc.filename}" was reprocessed successfully.`
        );
      }
      if (inspectedDoc?.id === doc.id && onInspectDocument) {
        const refreshed = await onInspectDocument(doc.id);
        setInspectedDoc(refreshed);
      }
    } catch (error) {
      setActionError(normalizeApiError(error).message);
    } finally {
      setRetryingId(null);
    }
  }

  async function handleIndexDocument(doc: KnowledgeDocument) {
    if (!onIndexDocument) return;
    setActionError(null);
    setActionSuccess(null);
    setIndexingId(doc.id);
    try {
      const updated = await onIndexDocument(doc.id);
      if (updated && updated.indexingStatus === 'Indexing Failed') {
        setActionError(
          updated.indexingError || 'Vector indexing failed for this document.'
        );
      } else {
        setActionSuccess(
          `"${doc.title || doc.filename}" vectors updated in ChromaDB (${
            updated?.indexedChunkCount ?? doc.chunkCount
          } chunks indexed).`
        );
      }
      if (inspectedDoc?.id === doc.id && onInspectDocument) {
        const refreshed = await onInspectDocument(doc.id);
        setInspectedDoc(refreshed);
      }
    } catch (error) {
      setActionError(normalizeApiError(error).message);
    } finally {
      setIndexingId(null);
    }
  }

  async function handleRebuildAll() {
    if (!onRebuildIndex) return;
    setActionError(null);
    setActionSuccess(null);
    setIsRebuildingIndex(true);
    try {
      const result = await onRebuildIndex();
      if (result) {
        setActionSuccess(
          `Vector index rebuilt: ${result.indexedDocuments}/${result.totalProcessedDocuments} processed documents indexed (${result.totalVectors} vectors).`
        );
      } else {
        setActionSuccess('Vector index rebuilt cleanly.');
      }
    } catch (error) {
      setActionError(normalizeApiError(error).message);
    } finally {
      setIsRebuildingIndex(false);
    }
  }

  async function handleInspect(doc: KnowledgeDocument) {
    setActionError(null);
    if (!onInspectDocument) {
      setInspectedDoc(doc);
      return;
    }

    setIsInspecting(true);
    setInspectedDoc(doc);
    try {
      const details = await onInspectDocument(doc.id);
      setInspectedDoc(details);
    } catch (error) {
      setActionError(normalizeApiError(error).message);
    } finally {
      setIsInspecting(false);
    }
  }

  const filteredDocuments = documents.filter((doc) => {
    const matchesCategory =
      categoryFilter === 'All' || doc.category === categoryFilter;
    const q = searchQuery.trim().toLowerCase();
    const matchesQuery =
      !q ||
      (doc.title ?? '').toLowerCase().includes(q) ||
      doc.filename.toLowerCase().includes(q) ||
      doc.category.toLowerCase().includes(q);
    return matchesCategory && matchesQuery;
  });

  return (
    <div className="space-y-6">
      {/* Document Upload Interface */}
      <Card>
        <CardHeader>
          <CardTitle>Upload Organizational Knowledge Document</CardTitle>
          <CardDescription>
            Add approved policies, technical guides, or onboarding documents to the persistent knowledge base.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {uploadError ? (
            <AlertBanner
              variant="error"
              message={uploadError}
              onDismiss={() => setUploadError(null)}
            />
          ) : null}

          {uploadSuccess ? (
            <AlertBanner
              variant="info"
              message={uploadSuccess}
              onDismiss={() => setUploadSuccess(null)}
            />
          ) : null}

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-[minmax(0,1.25fr)_minmax(290px,0.95fr)]">
            <div
              onDragOver={(e) => {
                e.preventDefault();
                setIsDragging(true);
              }}
              onDragLeave={() => setIsDragging(false)}
              onDrop={handleDrop}
              className={cn(
                'flex flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-7 text-center transition-colors',
                isDragging
                  ? 'border-indigo-500 bg-indigo-50/50'
                  : 'border-slate-200 bg-slate-50/70 hover:border-slate-300'
              )}
            >
              <div className="mb-3 flex h-11 w-11 items-center justify-center rounded-xl bg-white text-indigo-600 shadow-xs ring-1 ring-slate-200">
                <UploadCloud className="h-5 w-5" />
              </div>
              {selectedFile ? (
                <>
                  <p className="text-sm font-semibold text-slate-900">
                    {selectedFile.name}
                  </p>
                  <p className="mt-1 text-xs text-slate-500">
                    {selectedFile.size >= 1024 * 1024
                      ? `${(selectedFile.size / (1024 * 1024)).toFixed(1)} MB`
                      : `${Math.max(1, Math.round(selectedFile.size / 1024))} KB`}{' '}
                    · Ready to upload
                  </p>
                </>
              ) : (
                <>
                  <p className="text-sm font-semibold text-slate-800">
                    Drag and drop a company document here
                  </p>
                  <p className="mt-1 text-xs text-slate-500">
                    Supports PDF, DOCX, Markdown (.md), and TXT up to 15 MB
                  </p>
                </>
              )}
              <input
                ref={fileInputRef}
                type="file"
                accept=".pdf,.docx,.md,.txt"
                onChange={handleFileChange}
                className="sr-only"
                id="rag-document-file-input"
              />
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => fileInputRef.current?.click()}
                className="mt-4 bg-white"
              >
                {selectedFile ? 'Choose Different File' : 'Browse Files'}
              </Button>
            </div>

            <div className="flex flex-col justify-between rounded-xl border border-slate-200 bg-slate-50/50 p-4">
              <div className="space-y-3">
                <div>
                  <label
                    htmlFor="doc-title-input"
                    className="mb-1 block text-xs font-semibold text-slate-700"
                  >
                    Document Title
                  </label>
                  <Input
                    id="doc-title-input"
                    value={documentTitle}
                    onChange={(e) => setDocumentTitle(e.target.value)}
                    placeholder="Auto-filled from filename or enter title"
                    className="h-9 bg-white text-xs"
                  />
                </div>

                <div>
                  <label
                    htmlFor="doc-category-select"
                    className="mb-1 block text-xs font-semibold text-slate-700"
                  >
                    Knowledge Domain Category
                  </label>
                  <select
                    id="doc-category-select"
                    value={selectedCategory}
                    onChange={(e) =>
                      setSelectedCategory(e.target.value as KnowledgeDomain)
                    }
                    className="flex h-9 w-full rounded-lg border border-slate-200 bg-white px-3 text-xs text-slate-900 shadow-sm focus-visible:border-indigo-500 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-100"
                  >
                    {UPLOAD_CATEGORIES.map((category) => (
                      <option key={category} value={category}>
                        {category}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label
                    htmlFor="doc-description-input"
                    className="mb-1 block text-xs font-semibold text-slate-700"
                  >
                    Description <span className="font-normal text-slate-400">(optional)</span>
                  </label>
                  <textarea
                    id="doc-description-input"
                    rows={2}
                    value={documentDescription}
                    onChange={(e) => setDocumentDescription(e.target.value)}
                    placeholder="Brief summary of policy scope or target audience..."
                    className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs text-slate-900 shadow-sm focus-visible:border-indigo-500 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-100"
                  />
                </div>

                {isUploading ? (
                  <div className="space-y-1.5 rounded-lg border border-indigo-100 bg-indigo-50/70 p-2.5">
                    <div className="flex items-center justify-between text-[11px] font-medium text-indigo-800">
                      <span>Uploading & processing text chunks...</span>
                      <span>
                        {uploadProgress !== null ? `${uploadProgress}%` : ''}
                      </span>
                    </div>
                    <div className="h-1.5 w-full overflow-hidden rounded-full bg-indigo-100">
                      <div
                        className="h-full bg-indigo-600 transition-all"
                        style={{ width: `${uploadProgress ?? 60}%` }}
                      />
                    </div>
                  </div>
                ) : (
                  <p className="text-[11px] leading-relaxed text-slate-500">
                    Uploaded documents are validated, extracted, normalized, and split into deterministic text chunks ready for Phase 4B RAG retrieval.
                  </p>
                )}
              </div>

              <Button
                type="button"
                disabled={!selectedFile || isUploading}
                onClick={handleUploadSubmit}
                className="mt-4 w-full"
              >
                {isUploading ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    <span>Processing Document...</span>
                  </>
                ) : (
                  <>
                    <UploadCloud className="h-4 w-4" />
                    <span>Upload to Knowledge Base</span>
                  </>
                )}
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Uploaded Document List */}
      <Card>
        <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <CardTitle>
              Uploaded Knowledge Base Documents ({filteredDocuments.length})
            </CardTitle>
            <CardDescription>
              Track uploaded company documents, extraction status, and generated text chunks.
            </CardDescription>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <div className="relative w-full sm:w-52">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
              <Input
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search title or filename..."
                aria-label="Search uploaded documents"
                className="h-9 pl-8 text-xs"
              />
            </div>
            <select
              aria-label="Filter documents by category"
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="h-9 rounded-lg border border-slate-200 bg-white px-2.5 text-xs text-slate-700 shadow-sm focus-visible:border-indigo-500 focus-visible:outline-none"
            >
              <option value="All">All Categories</option>
              {filterCategories.map((category) => (
                <option key={category} value={category}>
                  {category}
                </option>
              ))}
            </select>
            {onRefresh ? (
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={onRefresh}
                disabled={isLoading}
                aria-label="Refresh knowledge base documents"
                className="h-9 bg-white text-xs"
              >
                <RefreshCw
                  className={cn('h-3.5 w-3.5', isLoading && 'animate-spin')}
                />
                <span>Refresh</span>
              </Button>
            ) : null}
            {onRebuildIndex && documents.length > 0 ? (
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => void handleRebuildAll()}
                disabled={isLoading || isRebuildingIndex}
                aria-label="Rebuild vector index"
                className="h-9 bg-white text-xs"
              >
                {isRebuildingIndex ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Database className="h-3.5 w-3.5" />
                )}
                <span>Rebuild Index</span>
              </Button>
            ) : null}
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          {errorMessage ? (
            <div className="flex flex-col gap-3 rounded-xl border border-rose-200 bg-rose-50/70 p-4 sm:flex-row sm:items-center sm:justify-between">
              <div className="flex items-start gap-2.5 text-xs text-rose-800">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
                <span>{errorMessage}</span>
              </div>
              {onRefresh ? (
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={onRefresh}
                  className="shrink-0 bg-white text-xs"
                >
                  Retry Loading
                </Button>
              ) : null}
            </div>
          ) : null}

          {actionError ? (
            <AlertBanner
              variant="error"
              message={actionError}
              onDismiss={() => setActionError(null)}
            />
          ) : null}

          {actionSuccess ? (
            <AlertBanner
              variant="info"
              message={actionSuccess}
              onDismiss={() => setActionSuccess(null)}
            />
          ) : null}

          {confirmDeleteDoc ? (
            <div
              role="alertdialog"
              aria-label="Confirm document deletion"
              className="flex flex-col gap-3 rounded-xl border border-amber-200 bg-amber-50/80 p-4 sm:flex-row sm:items-center sm:justify-between"
            >
              <div className="text-xs text-amber-900">
                <p className="font-semibold">
                  Delete &ldquo;{confirmDeleteDoc.title || confirmDeleteDoc.filename}&rdquo;?
                </p>
                <p className="mt-0.5 text-amber-800">
                  This permanently removes the stored file, extracted text, and{' '}
                  {confirmDeleteDoc.chunkCount} chunks.
                </p>
              </div>
              <div className="flex shrink-0 items-center gap-2">
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  disabled={deletingId === confirmDeleteDoc.id}
                  onClick={() => setConfirmDeleteDoc(null)}
                  className="bg-white text-xs"
                >
                  Cancel
                </Button>
                <Button
                  type="button"
                  variant="destructive"
                  size="sm"
                  disabled={deletingId === confirmDeleteDoc.id}
                  onClick={() => void handleConfirmDelete()}
                  className="text-xs"
                >
                  {deletingId === confirmDeleteDoc.id ? (
                    <>
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      <span>Deleting...</span>
                    </>
                  ) : (
                    <span>Confirm Delete</span>
                  )}
                </Button>
              </div>
            </div>
          ) : null}

          {isLoading ? (
            <div className="flex items-center justify-center gap-2.5 py-12 text-sm text-slate-500">
              <Loader2 className="h-4 w-4 animate-spin text-indigo-600" />
              <span>Loading knowledge base documents...</span>
            </div>
          ) : filteredDocuments.length === 0 ? (
            <EmptyState
              icon={<FileText className="h-5 w-5" />}
              title={
                documents.length === 0
                  ? 'No knowledge documents uploaded yet'
                  : 'No documents match your filter'
              }
              description={
                documents.length === 0
                  ? 'Upload an approved PDF, DOCX, TXT, or Markdown policy document above to get started.'
                  : 'Try adjusting your search query or clear the category filter.'
              }
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[820px] border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                    <th className="pb-3 pr-4">Document</th>
                    <th className="pb-3 pr-4">Category</th>
                    <th className="pb-3 pr-4">Format</th>
                    <th className="pb-3 pr-4">Upload Date</th>
                    <th className="pb-3 pr-4">Chunks</th>
                    <th className="pb-3 pr-4">Processing</th>
                    <th className="pb-3 pr-4">Vector Index</th>
                    <th className="pb-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {filteredDocuments.map((doc) => (
                    <tr key={doc.id} className="hover:bg-slate-50/60">
                      <td className="py-3.5 pr-4">
                        <div className="flex items-center gap-2.5">
                          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-slate-100 text-slate-600">
                            <FileText className="h-4 w-4" />
                          </div>
                          <div>
                            <p className="font-semibold text-slate-900">
                              {doc.title || doc.filename}
                            </p>
                            <p className="text-[11px] text-slate-500">
                              {doc.originalFilename ?? doc.filename} · {doc.fileSizeLabel} ·{' '}
                              {doc.uploadedBy}
                            </p>
                            {doc.status === 'Failed' && doc.processingError ? (
                              <p className="mt-0.5 text-[11px] text-rose-600">
                                {doc.processingError}
                              </p>
                            ) : null}
                            {doc.indexingStatus === 'Indexing Failed' &&
                            doc.indexingError ? (
                              <p className="mt-0.5 text-[11px] text-rose-600">
                                Index error: {doc.indexingError}
                              </p>
                            ) : null}
                          </div>
                        </div>
                      </td>
                      <td className="py-3.5 pr-4">
                        <Badge variant="info" className="text-[11px]">
                          {doc.category}
                        </Badge>
                      </td>
                      <td className="py-3.5 pr-4 font-medium text-slate-700">
                        {inferFileFormat(doc)}
                      </td>
                      <td className="py-3.5 pr-4 text-slate-600 tabular-nums">
                        {formatShortDate(doc.uploadedAt)}
                      </td>
                      <td className="py-3.5 pr-4 font-medium text-slate-700 tabular-nums">
                        {doc.chunkCount > 0 ? `${doc.chunkCount} chunks` : '—'}
                      </td>
                      <td className="py-3.5 pr-4">
                        <StatusBadge status={doc.status} />
                      </td>
                      <td className="py-3.5 pr-4">
                        <div className="space-y-1">
                          <StatusBadge
                            status={
                              doc.indexingStatus ??
                              (doc.status === 'Indexed' ? 'Indexed' : 'Not Indexed')
                            }
                          />
                          {doc.indexedChunkCount !== undefined &&
                          doc.indexedChunkCount > 0 ? (
                            <p className="text-[10px] text-slate-500 tabular-nums">
                              {doc.indexedChunkCount} vectors
                              {doc.lastIndexedAt
                                ? ` · ${formatShortDate(doc.lastIndexedAt)}`
                                : ''}
                            </p>
                          ) : null}
                        </div>
                      </td>
                      <td className="py-3.5 text-right">
                        <div className="inline-flex items-center justify-end gap-1.5">
                          <Button
                            type="button"
                            variant="ghost"
                            size="sm"
                            aria-label={`Inspect ${doc.title || doc.filename}`}
                            onClick={() => void handleInspect(doc)}
                            className="h-7 px-2 text-[11px] text-slate-600"
                          >
                            <Eye className="h-3.5 w-3.5" />
                            <span>Details</span>
                          </Button>
                          {doc.status === 'Processed' && onIndexDocument ? (
                            <Button
                              type="button"
                              variant="outline"
                              size="sm"
                              disabled={indexingId === doc.id}
                              aria-label={`Re-index ${doc.title || doc.filename}`}
                              onClick={() => void handleIndexDocument(doc)}
                              className="h-7 bg-white px-2 text-[11px]"
                            >
                              {indexingId === doc.id ? (
                                <Loader2 className="h-3.5 w-3.5 animate-spin" />
                              ) : (
                                <Database className="h-3.5 w-3.5" />
                              )}
                              <span>
                                {doc.indexingStatus === 'Indexed' ? 'Re-index' : 'Index'}
                              </span>
                            </Button>
                          ) : null}
                          {doc.status === 'Failed' && onRetryDocument ? (
                            <Button
                              type="button"
                              variant="outline"
                              size="sm"
                              disabled={retryingId === doc.id}
                              aria-label={`Retry processing ${doc.title || doc.filename}`}
                              onClick={() => void handleRetry(doc)}
                              className="h-7 bg-white px-2 text-[11px]"
                            >
                              {retryingId === doc.id ? (
                                <Loader2 className="h-3.5 w-3.5 animate-spin" />
                              ) : (
                                <RotateCcw className="h-3.5 w-3.5" />
                              )}
                              <span>Retry</span>
                            </Button>
                          ) : null}
                          {onDeleteDocument ? (
                            <Button
                              type="button"
                              variant="ghost"
                              size="sm"
                              aria-label={`Delete ${doc.title || doc.filename}`}
                              onClick={() => setConfirmDeleteDoc(doc)}
                              className="h-7 px-2 text-[11px] text-rose-600 hover:bg-rose-50 hover:text-rose-700"
                            >
                              <Trash2 className="h-3.5 w-3.5" />
                              <span>Delete</span>
                            </Button>
                          ) : null}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {/* Document Details Inspector */}
          {inspectedDoc ? (
            <div
              aria-label="Document details"
              className="rounded-xl border border-slate-200 bg-slate-50/70 p-4"
            >
              <div className="flex items-start justify-between gap-4 border-b border-slate-200 pb-3">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h4 className="text-sm font-semibold text-slate-900">
                      {inspectedDoc.title || inspectedDoc.filename}
                    </h4>
                    <StatusBadge status={inspectedDoc.status} />
                  </div>
                  <p className="mt-0.5 text-xs text-slate-500">
                    {inspectedDoc.id} · {inspectedDoc.originalFilename ?? inspectedDoc.filename}
                  </p>
                </div>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  aria-label="Close document details"
                  onClick={() => setInspectedDoc(null)}
                  className="h-7 px-2 text-slate-500"
                >
                  <X className="h-4 w-4" />
                </Button>
              </div>

              {isInspecting ? (
                <div className="flex items-center gap-2 py-4 text-xs text-slate-500">
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  <span>Loading document extraction details...</span>
                </div>
              ) : (
                <div className="mt-3 space-y-3 text-xs">
                  <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                    <div>
                      <p className="text-[11px] font-medium text-slate-500">Category</p>
                      <p className="mt-0.5 font-semibold text-slate-800">
                        {inspectedDoc.category}
                      </p>
                    </div>
                    <div>
                      <p className="text-[11px] font-medium text-slate-500">
                        Format & Size
                      </p>
                      <p className="mt-0.5 font-semibold text-slate-800">
                        {inferFileFormat(inspectedDoc)} · {inspectedDoc.fileSizeLabel}
                      </p>
                    </div>
                    <div>
                      <p className="text-[11px] font-medium text-slate-500">
                        Extracted Text
                      </p>
                      <p className="mt-0.5 flex items-center gap-1 font-semibold text-slate-800">
                        {inspectedDoc.hasExtractedText ? (
                          <>
                            <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                            <span>
                              Available
                              {inspectedDoc.extractedTextLength
                                ? ` (${inspectedDoc.extractedTextLength} chars)`
                                : ''}
                            </span>
                          </>
                        ) : (
                          <span>Not available</span>
                        )}
                      </p>
                    </div>
                    <div>
                      <p className="text-[11px] font-medium text-slate-500">
                        Chunks / Pages
                      </p>
                      <p className="mt-0.5 font-semibold text-slate-800">
                        {inspectedDoc.chunkCount} chunks
                        {inspectedDoc.pageCount
                          ? ` · ${inspectedDoc.pageCount} pages`
                          : ''}
                      </p>
                    </div>
                  </div>

                  {inspectedDoc.description ? (
                    <div>
                      <p className="text-[11px] font-medium text-slate-500">
                        Description
                      </p>
                      <p className="mt-0.5 text-slate-700">
                        {inspectedDoc.description}
                      </p>
                    </div>
                  ) : null}

                  {inspectedDoc.processingError ? (
                    <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-rose-800">
                      <span className="font-semibold">Processing Error: </span>
                      {inspectedDoc.processingError}
                    </div>
                  ) : null}

                  {inspectedDoc.indexingError ? (
                    <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-rose-800">
                      <span className="font-semibold">Indexing Error: </span>
                      {inspectedDoc.indexingError}
                    </div>
                  ) : null}

                  {inspectedDoc.chunksPreview &&
                  inspectedDoc.chunksPreview.length > 0 ? (
                    <div>
                      <p className="mb-1.5 text-[11px] font-medium text-slate-500">
                        Persisted Chunk Previews (Showing first{' '}
                        {inspectedDoc.chunksPreview.length})
                      </p>
                      <div className="space-y-2">
                        {inspectedDoc.chunksPreview.map((chunk) => (
                          <div
                            key={chunk.id}
                            className="rounded-lg border border-slate-200 bg-white p-2.5"
                          >
                            <div className="mb-1 flex items-center justify-between text-[11px] text-slate-500">
                              <span className="font-semibold text-slate-700">
                                Chunk #{chunk.chunkIndex + 1}
                              </span>
                              <span>
                                {chunk.charCount} chars
                                {chunk.pageStart
                                  ? ` · Page ${chunk.pageStart}${
                                      chunk.pageEnd && chunk.pageEnd !== chunk.pageStart
                                        ? `–${chunk.pageEnd}`
                                        : ''
                                    }`
                                  : ''}
                              </span>
                            </div>
                            <p className="line-clamp-3 text-[11px] leading-relaxed text-slate-600">
                              {chunk.contentPreview}
                            </p>
                          </div>
                        ))}
                      </div>
                    </div>
                  ) : null}
                </div>
              )}
            </div>
          ) : null}
        </CardContent>
      </Card>
    </div>
  );
}
