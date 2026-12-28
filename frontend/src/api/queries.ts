// Every server call the pages use. Queries read and cache; mutations change and then refresh.
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import type { About, DismissReason, FileDetail, ProjectDetail, ProjectOverview, ProjectRef, ReviewDetail, User } from '../types';
import { api, ApiError } from './client';

export const useMe = () =>
  useQuery({
    queryKey: ['me'],
    queryFn: async () => {
      try {
        return await api<User>('/auth/me');
      } catch (error) {
        if (error instanceof ApiError && error.status === 401) return null; // signed out
        throw error;
      }
    },
    staleTime: Infinity,
  });

export function useSignIn(path: '/auth/login' | '/auth/register') {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (body: { email: string; password: string; fullName?: string }) => api<User>(path, 'POST', body),
    onSuccess: (user) => client.setQueryData(['me'], user),
  });
}

export function useSignOut() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () => api<void>('/auth/logout', 'POST'),
    onSuccess: () => {
      // Drop the previous user's data so the next person cannot see it.
      client.removeQueries({ predicate: (query) => query.queryKey[0] !== 'me' });
      client.setQueryData(['me'], null);
    },
  });
}

export const useProjects = () =>
  useQuery({ queryKey: ['projects'], queryFn: () => api<ProjectOverview[]>('/projects') });

export const useProject = (id: string) =>
  useQuery({ queryKey: ['project', id], queryFn: () => api<ProjectDetail>(`/projects/${id}`) });

export const useReview = (id: string) =>
  useQuery({ queryKey: ['review', id], queryFn: () => api<ReviewDetail>(`/reviews/${id}`) });

export const useFile = (id: string) =>
  useQuery({ queryKey: ['file', id], queryFn: () => api<FileDetail>(`/files/${id}`) });

/** The rules only change when the server is updated. */
export const useAbout = () =>
  useQuery({ queryKey: ['about'], queryFn: () => api<About>('/about'), staleTime: Infinity });

/** After any change, everything that shows findings or totals is fetched again when needed. */
function useProjectMutation<Input, Output>(send: (input: Input) => Promise<Output>) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: send,
    onSuccess: () => Promise.all(
      ['projects', 'project', 'review', 'file'].map((key) => client.invalidateQueries({ queryKey: [key] })),
    ),
  });
}

export const useCreateProject = () =>
  useProjectMutation((name: string) => api<ProjectRef>('/projects', 'POST', { name }));

export const useDeleteProject = () =>
  useProjectMutation((id: number) => api<void>(`/projects/${id}`, 'DELETE'));

export const useCreateReview = (projectId: string) =>
  useProjectMutation(({ label, files }: { label: string; files: File[] }) => {
    const form = new FormData();
    form.append('label', label);
    files.forEach((file) => form.append('files', file, file.name));
    return api<ReviewDetail>(`/projects/${projectId}/reviews`, 'POST', form);
  });

export const useDismiss = () =>
  useProjectMutation(({ id, ...body }: { id: number; reason: DismissReason; note: string }) =>
    api<void>(`/findings/${id}/dismissal`, 'PUT', body));

export const useRestore = () =>
  useProjectMutation((id: number) => api<void>(`/findings/${id}/dismissal`, 'DELETE'));
