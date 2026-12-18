import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { AuthProvider } from '@/context/AuthContext';
import { AppRoutes } from '@/App';

function renderAtRoute(initialRoute: string) {
  return render(
    <AuthProvider>
      <MemoryRouter initialEntries={[initialRoute]}>
        <AppRoutes />
      </MemoryRouter>
    </AuthProvider>
  );
}

describe('AI-Powered Employee Support Agent Frontend', () => {
  it('renders login form without signup or forgot-password flows', () => {
    renderAtRoute('/login');

    expect(
      screen.getByRole('heading', { name: /sign in to your account/i })
    ).toBeInTheDocument();
    expect(screen.getByLabelText(/corporate email/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/^password$/i)).toBeInTheDocument();
    expect(
      screen.getByRole('checkbox', { name: /remember me/i })
    ).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /sign in/i })).toBeInTheDocument();

    expect(screen.queryByText(/sign up/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/register/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/forgot password/i)).not.toBeInTheDocument();
  });

  it('validates email and password fields and toggles password visibility', async () => {
    const user = userEvent.setup();
    renderAtRoute('/login');

    await user.click(screen.getByRole('button', { name: /sign in/i }));
    expect(
      screen.getByText(/corporate email address is required/i)
    ).toBeInTheDocument();
    expect(screen.getByText(/password is required/i)).toBeInTheDocument();

    const passwordInput = screen.getByLabelText(/^password$/i) as HTMLInputElement;
    expect(passwordInput.type).toBe('password');

    await user.click(screen.getByRole('button', { name: /show password/i }));
    expect(passwordInput.type).toBe('text');
  });

  it('previews Employee Portal and enforces role restriction against /hr', async () => {
    const user = userEvent.setup();
    renderAtRoute('/login');

    await user.click(screen.getByRole('button', { name: /employee portal/i }));

    expect(
      await screen.findByRole('heading', { name: /ai employee support assistant/i })
    ).toBeInTheDocument();
    expect(screen.getByText(/leave balance/i)).toBeInTheDocument();
    expect(screen.getByText(/source references/i)).toBeInTheDocument();

    // Navigating directly to /hr while signed in as Employee must be restricted
    window.sessionStorage.setItem('esa_demo_preview_role', 'employee');
    renderAtRoute('/hr');
    expect(
      await screen.findByRole('heading', { name: /access restricted/i })
    ).toBeInTheDocument();
  });

  it('previews HR Dashboard with leave management, tickets, and knowledge base', async () => {
    const user = userEvent.setup();
    renderAtRoute('/login');

    await user.click(screen.getByRole('button', { name: /hr dashboard/i }));

    expect(
      await screen.findByRole('heading', { name: /hr operations overview/i })
    ).toBeInTheDocument();
    expect(
      screen.getByRole('heading', { name: /pending leave requests/i })
    ).toBeInTheDocument();
    expect(
      screen.getByRole('heading', { name: /hr support ticket queue/i })
    ).toBeInTheDocument();

    const nav = screen.getByRole('navigation', { name: /workspace navigation/i });
    await user.click(within(nav).getByRole('button', { name: /knowledge base/i }));
    expect(
      await screen.findByText(/upload organizational knowledge document/i)
    ).toBeInTheDocument();
    expect(screen.getByText('HR_Leave_Policy_2026.pdf')).toBeInTheDocument();
  });

  it('supports starting a new AI Assistant conversation and sending a prompt in preview mode', async () => {
    const user = userEvent.setup();
    renderAtRoute('/login');

    await user.click(screen.getByRole('button', { name: /employee portal/i }));
    await user.click(screen.getByRole('button', { name: /^new conversation$/i }));

    expect(await screen.findByText(/welcome back, arun/i)).toBeInTheDocument();

    const input = screen.getByLabelText(/ask the ai employee support assistant/i);
    await user.type(input, 'Check my current leave balance');
    await user.click(screen.getByRole('button', { name: /send message/i }));

    expect(
      await screen.findByText(/here is your current simulated leave balance/i)
    ).toBeInTheDocument();
  });
});
