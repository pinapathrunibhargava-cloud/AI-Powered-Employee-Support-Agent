import { useId, useState } from 'react';
import { BookOpen, ChevronDown, ChevronUp, FileText } from 'lucide-react';
import { Badge } from '@/components/ui/Badge';
import type { SourceCitation } from '@/types';

interface SourceCitationListProps {
  citations: SourceCitation[];
}

function formatCitationLocation(citation: SourceCitation): string | null {
  if (citation.pageStart != null) {
    if (citation.pageEnd != null && citation.pageEnd !== citation.pageStart) {
      return `Pages ${citation.pageStart}–${citation.pageEnd}`;
    }
    return `Page ${citation.pageStart}`;
  }
  if (citation.section) {
    return citation.section;
  }
  return null;
}

export function SourceCitationList({ citations }: SourceCitationListProps) {
  const [expanded, setExpanded] = useState(false);
  const panelId = useId();

  if (citations.length === 0) {
    return null;
  }

  return (
    <div className="mt-3 rounded-xl border border-slate-200/90 bg-slate-50/80 p-3">
      <button
        type="button"
        aria-expanded={expanded}
        aria-controls={panelId}
        onClick={() => setExpanded((prev) => !prev)}
        className="flex w-full items-center justify-between rounded-md text-left text-xs font-semibold text-slate-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500"
      >
        <span className="flex items-center gap-1.5">
          <BookOpen className="h-3.5 w-3.5 text-indigo-600" />
          <span>Source References ({citations.length})</span>
        </span>
        {expanded ? (
          <ChevronUp className="h-3.5 w-3.5 text-slate-400" />
        ) : (
          <ChevronDown className="h-3.5 w-3.5 text-slate-400" />
        )}
      </button>

      {expanded ? (
        <div id={panelId} className="mt-2.5 space-y-2">
          {citations.map((citation) => {
            const filename = citation.sourceFilename || citation.filename;
            const category = citation.category || citation.domain;
            const location = formatCitationLocation(citation);

            return (
              <div
                key={citation.id}
                className="rounded-lg border border-slate-200 bg-white p-2.5 shadow-xs"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex min-w-0 items-center gap-2">
                    <FileText className="h-3.5 w-3.5 shrink-0 text-indigo-600" />
                    <span className="truncate text-xs font-semibold text-slate-900">
                      {citation.documentTitle}
                    </span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <Badge variant="info" className="px-2 py-0 text-[10px]">
                      {category}
                    </Badge>
                    {citation.relevanceScore !== undefined &&
                    citation.relevanceScore !== null ? (
                      <span className="text-[10px] font-medium text-slate-400 tabular-nums">
                        {Math.round(citation.relevanceScore * 100)}% match
                      </span>
                    ) : null}
                  </div>
                </div>
                <p className="mt-1 text-[11px] font-medium text-slate-500">
                  {filename}
                  {location ? ` · ${location}` : ''}
                  {citation.chunkIndex !== undefined && citation.chunkIndex !== null
                    ? ` · Chunk #${citation.chunkIndex + 1}`
                    : ''}
                </p>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                  “{citation.excerpt}”
                </p>
              </div>
            );
          })}
        </div>
      ) : null}
    </div>
  );
}
