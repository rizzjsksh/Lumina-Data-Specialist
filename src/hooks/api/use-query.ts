// @/hooks/api/use-query.ts
'use client';

import { useQuery, useMutation, useQueryClient, UseQueryOptions, UseMutationOptions } from '@tanstack/react-query';
import { apiClient } from '@/lib/api/client';
import { queryKeys } from '@/lib/api/query';
import type { PaginationParams, ApiResponse, PaginatedResponse } from '@/types/api';

export function useApiQuery<T>(
  key: readonly unknown[],
  url: string,
  params?: PaginationParams,
  options?: Partial<UseQueryOptions<ApiResponse<T>>>
) {
  return useQuery<ApiResponse<T>>({
    queryKey: key,
    queryFn: () => apiClient.get<T>(url, params),
    ...options,
  });
}

export function usePaginatedQuery<T>(
  key: readonly unknown[],
  url: string,
  params?: PaginationParams,
  options?: Partial<UseQueryOptions<PaginatedResponse<T>>>
) {
  return useQuery<PaginatedResponse<T>>({
    queryKey: key,
    queryFn: () => apiClient.getPaginated<T>(url, params),
    ...options,
  });
}

export function useApiMutation<TData, TVariables>(
  mutationFn: (variables: TVariables) => Promise<ApiResponse<TData>>,
  options?: Partial<UseMutationOptions<ApiResponse<TData>, Error, TVariables>>
) {
  const queryClient = useQueryClient();
  
  return useMutation<ApiResponse<TData>, Error, TVariables>({
    mutationFn,
    onSuccess: (data, variables, context) => {
      queryClient.invalidateQueries({ queryKey: ['auth', 'user'] });
      options?.onSuccess?.(data, variables, context);
    },
    ...options,
  });
}

export function useApiPost<TData, TVariables>(
  url: string,
  options?: Partial<UseMutationOptions<ApiResponse<TData>, Error, TVariables>>
) {
  return useApiMutation<TData, TVariables>(
    (variables) => apiClient.post<TData>(url, variables),
    options
  );
}

export function useApiPut<TData, TVariables>(
  url: string,
  options?: Partial<UseMutationOptions<ApiResponse<TData>, Error, TVariables>>
) {
  return useApiMutation<TData, TVariables>(
    (variables) => apiClient.put<TData>(url, variables),
    options
  );
}

export function useApiPatch<TData, TVariables>(
  url: string,
  options?: Partial<UseMutationOptions<ApiResponse<TData>, Error, TVariables>>
) {
  return useApiMutation<TData, TVariables>(
    (variables) => apiClient.patch<TData>(url, variables),
    options
  );
}

export function useApiDelete<TData>(
  url: string,
  options?: Partial<UseMutationOptions<ApiResponse<TData>, Error, void>>
) {
  return useApiMutation<TData, void>(
    () => apiClient.delete<TData>(url),
    options
  );
}

export function useInvalidateQuery(key: readonly unknown[]) {
  const queryClient = useQueryClient();
  return () => queryClient.invalidateQueries({ queryKey: key });
}

export function usePrefetchQuery<T>(key: readonly unknown[], queryFn: () => Promise<T>) {
  const queryClient = useQueryClient();
  return () => queryClient.prefetchQuery({ queryKey: key, queryFn });
}