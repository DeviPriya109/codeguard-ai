import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { cleanup, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import type { Finding } from '../types';
import { FindingCard } from './FindingCard';

const finding: Finding = {
  id: 5, fileId: 1, rule: 'SILENT_EXCEPT', severity: 'MEDIUM', line: 3, message: 'Exception is caught and nothing is done.', isNew: true, dismissal: null,
};
const fetchMock = vi.fn(async (_url: string, _init?: RequestInit) => new Response(null, { status: 204 }));

beforeEach(() => {
  fetchMock.mockClear();
  vi.stubGlobal('fetch', fetchMock);
  document.cookie = 'csrftoken=token-1';
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

function show(changes: Partial<Finding> = {}) {
  const client = new QueryClient();
  client.setQueryData(['about'], { rules: [{ rule: 'SILENT_EXCEPT', title: 'Every error silently ignored', why: 'Why.', fix: 'Log it.' }] });
  render(<QueryClientProvider client={client}><FindingCard finding={{ ...finding, ...changes }} /></QueryClientProvider>);
}

it('needs a note, then sends the decision with the CSRF token', async () => {
  show();
  await userEvent.click(screen.getByRole('button', { name: 'Dismiss' }));
  await userEvent.click(screen.getByRole('button', { name: 'Dismiss finding' }));
  expect(screen.getByText(/Add a short note/)).toBeTruthy();
  expect(fetchMock).not.toHaveBeenCalled();

  await userEvent.selectOptions(screen.getByLabelText('Reason'), 'ACCEPTED_RISK');
  await userEvent.type(screen.getByLabelText('Note'), 'Closed on purpose');
  await userEvent.click(screen.getByRole('button', { name: 'Dismiss finding' }));
  await waitFor(() => expect(fetchMock).toHaveBeenCalledOnce());
  const [url, init] = fetchMock.mock.calls[0];
  expect(url).toBe('/api/findings/5/dismissal');
  expect(init?.headers).toMatchObject({ 'X-CSRFToken': 'token-1' });
  expect(JSON.parse(String(init?.body))).toEqual({ reason: 'ACCEPTED_RISK', note: 'Closed on purpose' });
});

it('shows a dismissed finding with its note and a way back', () => {
  show({ dismissal: { reason: 'FALSE_POSITIVE', note: 'Handled above' } });
  expect(screen.getByText(/Handled above/)).toBeTruthy();
  expect(screen.queryByRole('button', { name: 'Dismiss' })).toBeNull();
  expect(screen.getByRole('button', { name: 'Reopen' })).toBeTruthy();
});
