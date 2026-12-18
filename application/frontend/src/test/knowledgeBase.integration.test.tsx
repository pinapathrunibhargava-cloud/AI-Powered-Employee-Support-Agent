import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import type { AxiosAdapter, AxiosResponse } from 'axios';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { AppRoutes } from '@/App';
import { AuthProvider } from '@/context/AuthContext';
import { apiClient, TOKEN_STORAGE_KEY } from '@/services/apiClient';
import type { AuthUser } from '@/types';

const HR_USER: AuthUser = {
  id: 'hr-0208',
  employeeCode: 'HR-0208',
  name: 'Priya Sharma',
  email: 'priya.sharma@acme-enterprise.demo',
  role: 'hr',
  title: 'HR Executive',
  department: 'Human Resources',
};

interface MockBackendDoc {
  id: string;
  title: string;
  originalFilename: string;
  category: string;
  description?: string | null;
  fileExtension: string;
  fileFormat: string;
  fileSizeBytes: number;
  status: 'Uploaded' | 'Processing' | 'Processed' | 'Failed';
  pageCount?: number | null;
  chunkCount: number;
  extractedTextLength: number;
  hasExtractedText: boolean;
  processingError?: string | null;
  uploadedById: string;
  uploadedByName: string;
  uploadedAt: string;
  updatedAt: string;
  chunksPreview?: Array<{
    id: string;
    chunkIndex: number;
    charCount: number;
    pageStart?: number | null;
    pageEnd?: number | null;
    contentPreview: string;
  }>;
}

const originalAdapter = apiClient.defaults.adapter;

function mockAxiosAdapter(
  handler: (config: Parameters<AxiosAdapter>[0]) => Promise<AxiosResponse> | AxiosResponse
) {
  apiClient.defaults.adapter = async (config) => handler(config);
}

function renderHrDashboard(route = '/hr') {
  window.sessionStorage.setItem(TOKEN_STORAGE_KEY, 'jwt-hr-kb-token');
  return render(
    <AuthProvider>
      <MemoryRouter initialEntries={[route]}>
        <AppRoutes />
      </MemoryRouter>
    </AuthProvider>
  );
}

async function openKnowledgeBaseTab(user: ReturnType<typeof userEvent.setup>) {
  await screen.findByRole('heading', { name: /hr operations overview/i });
  const nav = screen.getByRole('navigation', { name: /workspace navigation/i });
  await user.click(within(nav).getByRole('button', { name: /knowledge base/i }));
  await screen.findByText(/upload organizational knowledge document/i);
}

afterEach(() => {
  apiClient.defaults.adapter = originalAdapter;
  vi.restoreAllMocks();
});

describe('Phase 4A HR Knowledge Base Integration', () => {
  it('shows loading state, empty state, validates uploads, and uploads + refreshes documents', async () => {
    const user = userEvent.setup({ applyAccept: false });
    let docsStore: MockBackendDoc[] = [];
    let listCallCount = 0;
    let resolveList!: () => void;
    const listGate = new Promise<void>((resolve) => {
      resolveList = resolve;
    });

    mockAxiosAdapter(async (config) => {
      if (config.url === '/auth/me') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: HR_USER };
      }
      if (config.url === '/hr/leave-requests') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      if (config.url === '/hr/tickets') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      if (config.url === '/hr/knowledge-base/documents' && config.method === 'get') {
        listCallCount += 1;
        if (listCallCount === 1) {
          await listGate;
        }
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: {
            items: docsStore,
            total: docsStore.length,
            page: 1,
            pageSize: 50,
            totalPages: 1,
          },
        };
      }
      if (config.url === '/hr/knowledge-base/documents' && config.method === 'post') {
        expect(config.headers?.Authorization).toBe('Bearer jwt-hr-kb-token');
        const created: MockBackendDoc = {
          id: 'DOC-4A01',
          title: 'Annual Leave Policy 2026',
          originalFilename: 'annual_leave_policy.pdf',
          category: 'Leave & Attendance',
          description: 'Covers paid time off rules.',
          fileExtension: '.pdf',
          fileFormat: 'PDF',
          fileSizeBytes: 24576,
          status: 'Processed',
          pageCount: 3,
          chunkCount: 6,
          extractedTextLength: 4200,
          hasExtractedText: true,
          processingError: null,
          uploadedById: HR_USER.id,
          uploadedByName: HR_USER.name,
          uploadedAt: '2026-12-17T10:00:00Z',
          updatedAt: '2026-12-17T10:00:01Z',
        };
        docsStore = [created, ...docsStore];
        return { status: 201, statusText: 'Created', headers: {}, config, data: created };
      }
      return { status: 404, statusText: 'Not Found', headers: {}, config, data: {} };
    });

    renderHrDashboard('/hr');
    await openKnowledgeBaseTab(user);

    // Loading state displayed before initial fetch resolves
    expect(screen.getByText(/loading knowledge base documents/i)).toBeInTheDocument();
    resolveList();

    // Empty state displayed once empty array arrives
    expect(
      await screen.findByText(/no knowledge documents uploaded yet/i)
    ).toBeInTheDocument();

    const fileInput = document.getElementById('rag-document-file-input') as HTMLInputElement;

    // Validation: unsupported extension
    const exeFile = new File(['MZ'], 'script.exe', { type: 'application/octet-stream' });
    await user.upload(fileInput, exeFile);
    expect(
      await screen.findByText(/unsupported file format/i)
    ).toBeInTheDocument();

    // Validation: empty 0-byte file
    const emptyFile = new File([], 'empty.txt', { type: 'text/plain' });
    await user.upload(fileInput, emptyFile);
    expect(await screen.findByText(/selected file is empty/i)).toBeInTheDocument();

    // Validation: oversized (> 15 MB) file
    const hugeFile = new File(['x'], 'oversized.pdf', { type: 'application/pdf' });
    Object.defineProperty(hugeFile, 'size', { value: 16 * 1024 * 1024 });
    await user.upload(fileInput, hugeFile);
    expect(
      await screen.findByText(/exceeds the 15 mb upload limit/i)
    ).toBeInTheDocument();

    // Valid PDF upload
    const pdfFile = new File(['%PDF-1.4\nsample policy'], 'annual_leave_policy.pdf', {
      type: 'application/pdf',
    });
    await user.upload(fileInput, pdfFile);
    const titleInput = screen.getByLabelText(/document title/i);
    await user.clear(titleInput);
    await user.type(titleInput, 'Annual Leave Policy 2026');
    await user.selectOptions(
      screen.getByLabelText(/knowledge domain category/i),
      'Leave & Attendance'
    );
    await user.type(
      screen.getByLabelText(/description/i),
      'Covers paid time off rules.'
    );
    await user.click(screen.getByRole('button', { name: /upload to knowledge base/i }));

    expect(
      await screen.findByText(/annual leave policy 2026.*processed/i)
    ).toBeInTheDocument();
    expect(screen.getByText('annual_leave_policy.pdf · 24 KB · Priya Sharma')).toBeInTheDocument();
    expect(screen.getByText('6 chunks')).toBeInTheDocument();
    expect(screen.getByText('Processed')).toBeInTheDocument();
  });

  it('handles upload failures, retry failed processing, detail inspection, and delete confirmation', async () => {
    const user = userEvent.setup();
    let docsStore: MockBackendDoc[] = [
      {
        id: 'DOC-FAIL1',
        title: 'Scanned Benefits PDF',
        originalFilename: 'scanned_benefits.pdf',
        category: 'HR Policies',
        description: null,
        fileExtension: '.pdf',
        fileFormat: 'PDF',
        fileSizeBytes: 512000,
        status: 'Failed',
        pageCount: 2,
        chunkCount: 0,
        extractedTextLength: 0,
        hasExtractedText: false,
        processingError: 'Scanned PDFs require OCR, which is not supported.',
        uploadedById: HR_USER.id,
        uploadedByName: HR_USER.name,
        uploadedAt: '2026-12-17T08:00:00Z',
        updatedAt: '2026-12-17T08:00:05Z',
      },
    ];

    mockAxiosAdapter((config) => {
      if (config.url === '/auth/me') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: HR_USER };
      }
      if (config.url === '/hr/leave-requests') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      if (config.url === '/hr/tickets') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      if (config.url === '/hr/knowledge-base/documents' && config.method === 'get') {
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: {
            items: docsStore,
            total: docsStore.length,
            page: 1,
            pageSize: 50,
            totalPages: 1,
          },
        };
      }
      if (config.url === '/hr/knowledge-base/documents' && config.method === 'post') {
        return Promise.reject({
          isAxiosError: true,
          response: {
            status: 422,
            data: { detail: 'File content does not match a valid PDF document header.' },
          },
        });
      }
      if (
        config.url === '/hr/knowledge-base/documents/DOC-FAIL1/retry' &&
        config.method === 'post'
      ) {
        const retried: MockBackendDoc = {
          ...docsStore[0],
          status: 'Processed',
          chunkCount: 4,
          extractedTextLength: 1850,
          hasExtractedText: true,
          processingError: null,
        };
        docsStore = [retried];
        return { status: 200, statusText: 'OK', headers: {}, config, data: retried };
      }
      if (
        config.url === '/hr/knowledge-base/documents/DOC-FAIL1' &&
        config.method === 'get'
      ) {
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: {
            ...docsStore[0],
            chunksPreview: [
              {
                id: 'CHK-1',
                chunkIndex: 0,
                charCount: 420,
                pageStart: 1,
                pageEnd: 1,
                contentPreview: 'Employee medical and dental benefits summary.',
              },
            ],
          },
        };
      }
      if (
        config.url === '/hr/knowledge-base/documents/DOC-FAIL1' &&
        config.method === 'delete'
      ) {
        docsStore = [];
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: { message: 'Document DOC-FAIL1 deleted successfully.' },
        };
      }
      return { status: 404, statusText: 'Not Found', headers: {}, config, data: {} };
    });

    renderHrDashboard('/hr');
    await openKnowledgeBaseTab(user);

    // Failed doc & processing error visible
    expect(await screen.findByText('Scanned Benefits PDF')).toBeInTheDocument();
    expect(screen.getByText('Failed')).toBeInTheDocument();
    expect(
      screen.getByText(/scanned pdfs require ocr/i)
    ).toBeInTheDocument();

    // Backend upload rejection shows exact server validation error
    const fileInput = document.getElementById('rag-document-file-input') as HTMLInputElement;
    await user.upload(
      fileInput,
      new File(['not-a-pdf'], 'spoofed.pdf', { type: 'application/pdf' })
    );
    await user.click(screen.getByRole('button', { name: /upload to knowledge base/i }));
    expect(
      await screen.findByText(/does not match a valid pdf document header/i)
    ).toBeInTheDocument();

    // Retry failed processing succeeds and refreshes list
    await user.click(
      screen.getByRole('button', { name: /retry processing scanned benefits pdf/i })
    );
    expect(
      await screen.findByText(/reprocessed successfully/i)
    ).toBeInTheDocument();
    expect(screen.getByText('Processed')).toBeInTheDocument();
    expect(screen.getByText('4 chunks')).toBeInTheDocument();

    // Inspect document details
    await user.click(
      screen.getByRole('button', { name: /inspect scanned benefits pdf/i })
    );
    expect(
      await screen.findByText(/employee medical and dental benefits summary/i)
    ).toBeInTheDocument();

    // Delete requires confirmation; cancelling keeps document, confirming deletes it
    await user.click(
      screen.getByRole('button', { name: /delete scanned benefits pdf/i })
    );
    const dialog = screen.getByRole('alertdialog', {
      name: /confirm document deletion/i,
    });
    await user.click(within(dialog).getByRole('button', { name: /^cancel$/i }));
    expect(screen.getAllByText('Scanned Benefits PDF').length).toBeGreaterThan(0);

    await user.click(
      screen.getByRole('button', { name: /delete scanned benefits pdf/i })
    );
    const confirmDialog = screen.getByRole('alertdialog', {
      name: /confirm document deletion/i,
    });
    await user.click(
      within(confirmDialog).getByRole('button', { name: /confirm delete/i })
    );

    expect(
      await screen.findByText(/no knowledge documents uploaded yet/i)
    ).toBeInTheDocument();
  });

  it('shows network failure error and retries loading without falling back to demo documents', async () => {
    const user = userEvent.setup();
    let shouldFail = true;

    mockAxiosAdapter((config) => {
      if (config.url === '/auth/me') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: HR_USER };
      }
      if (config.url === '/hr/leave-requests') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      if (config.url === '/hr/tickets') {
        return { status: 200, statusText: 'OK', headers: {}, config, data: [] };
      }
      if (config.url === '/hr/knowledge-base/documents' && config.method === 'get') {
        if (shouldFail) {
          return Promise.reject({
            isAxiosError: true,
            message: 'Network Error',
          });
        }
        return {
          status: 200,
          statusText: 'OK',
          headers: {},
          config,
          data: {
            items: [
              {
                id: 'DOC-LIVE',
                title: 'Company Security Guide',
                originalFilename: 'security_guide.md',
                category: 'Company Policies',
                description: null,
                fileExtension: '.md',
                fileFormat: 'Markdown',
                fileSizeBytes: 2048,
                status: 'Processed',
                pageCount: null,
                chunkCount: 2,
                extractedTextLength: 1400,
                hasExtractedText: true,
                processingError: null,
                uploadedById: HR_USER.id,
                uploadedByName: HR_USER.name,
                uploadedAt: '2026-12-17T11:00:00Z',
                updatedAt: '2026-12-17T11:00:00Z',
              },
            ],
            total: 1,
            page: 1,
            pageSize: 50,
            totalPages: 1,
          },
        };
      }
      return { status: 404, statusText: 'Not Found', headers: {}, config, data: {} };
    });

    renderHrDashboard('/hr');
    await openKnowledgeBaseTab(user);

    expect(
      await screen.findByText(/verify the backend server is running/i)
    ).toBeInTheDocument();
    // Demo data must NOT bleed into an authenticated HR session
    expect(screen.queryByText('HR_Leave_Policy_2026.pdf')).not.toBeInTheDocument();

    shouldFail = false;
    await user.click(screen.getByRole('button', { name: /retry loading/i }));
    expect(await screen.findByText('Company Security Guide')).toBeInTheDocument();
  });
});
