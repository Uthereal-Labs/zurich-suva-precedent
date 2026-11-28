// The highlights and comments of the experts on the original ruling. Other experts add them too: the list is read
// again when the window comes back.

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { client, unwrap } from "./client";
import { keys } from "./queries";
import type { AnnotationInput } from "./types";

interface Options {
  /** Shows an error. */
  onError?: (error: Error) => void;
}

export function useAnnotations(rulingId: string) {
  return useQuery({
    queryKey: keys.annotations(rulingId),
    queryFn: async () => unwrap(await client.GET("/api/rulings/{ruling_id}/annotations", { params: { path: { ruling_id: rulingId } } })),
    staleTime: 0,
    refetchOnWindowFocus: true,
  });
}

export function useAddAnnotation(rulingId: string, options: Options = {}) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (body: AnnotationInput) =>
      unwrap(await client.POST("/api/rulings/{ruling_id}/annotations", { params: { path: { ruling_id: rulingId } }, body })),
    onSuccess: (annotations) => queryClient.setQueryData(keys.annotations(rulingId), annotations),
    onError: (error) => options.onError?.(error),
  });
}

export function useDeleteAnnotation(rulingId: string, options: Options = {}) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (annotationId: number) => {
      const result = await client.DELETE("/api/annotations/{annotation_id}", { params: { path: { annotation_id: annotationId } } });
      if (!result.response.ok) unwrap(result);
    },
    onSettled: () => queryClient.invalidateQueries({ queryKey: keys.annotations(rulingId) }),
    onError: (error) => options.onError?.(error),
  });
}
