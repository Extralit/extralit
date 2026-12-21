import { computed, ref, shallowRef, watch } from "vue";
import { useResolve } from "ts-injecty";
import { GetWorkspaceProjectionUseCase } from "~/v1/domain/usecases/get-workspace-projection-use-case";
import type { WorkspaceProjection } from "~/v1/domain/entities/projection/WorkspaceProjection";
import { buildAnnotationUrl, ANNOTATION_CELL_LINKS_ENABLED } from "~/v1/domain/entities/projection/grid-adapter";
// Documented v1 exception: workspace selection survives Phase 6 (see plan Global Constraints).
import { useWorkspaces } from "~/v1/infrastructure/storage/WorkspaceStorage";

export const useExtractionsViewModel = (workspaceIdOverride?: string | null) => {
  const getWorkspaceProjectionUseCase = useResolve(GetWorkspaceProjectionUseCase);
  const workspacesStore = useWorkspaces();

  // shallowRef: preserves the exact WorkspaceProjection instance the use-case returns
  // (avoids Vue wrapping it in a reactive Proxy) — the grid's `bandParity`/`toPerspectiveData`
  // adapters and view-model identity assertions both rely on referential equality.
  const projection = shallowRef<WorkspaceProjection | null>(null);
  const isLoading = ref(false);
  const loadFailed = ref(false);
  // Distinguishes "no load has settled yet" from "loaded, and genuinely empty" — without it,
  // the page's empty-state branch (`!projection || !projection.rows.length`) is briefly true
  // on every first paint, before `isLoading` flips true, flashing "no extracted references"
  // ahead of the spinner.
  const hasLoaded = ref(false);

  const workspaceId = computed(() => workspaceIdOverride ?? workspacesStore.get().selectedWorkspace?.id ?? null);

  // Race-safety: `load()` can be re-entered concurrently — e.g. `ensureWorkspaces()` flips
  // `workspaceId` from null to a real id mid-flight, firing `watch(workspaceId, load)` before
  // the page's own `await load()` continuation resumes, or the user switches workspace while a
  // load is still in flight. `requestToken` lets a stale in-flight call detect it has been
  // superseded before it writes to shared state; `inFlight` dedupes concurrent calls for the
  // same workspace id into a single `execute()` call.
  let requestToken = 0;
  let inFlight: { workspaceId: string; token: number; promise: Promise<void> } | null = null;

  const load = (): Promise<void> => {
    const id = workspaceId.value;
    if (!id) {
      // Bump the token so any in-flight load for a previous (now-deselected) workspace is
      // recognized as superseded when it settles, instead of committing a projection for a
      // workspace the user is no longer in. `inFlight` is deliberately left alone: the
      // in-flight call's own `finally` clears it, and the currency check in the dedupe guard
      // below stops a reselect of this same workspace from adopting the now-stale entry.
      ++requestToken;
      projection.value = null;
      isLoading.value = false;
      loadFailed.value = false;
      return Promise.resolve();
    }

    // The dedupe guard requires *currency*, not just a matching id. A superseded call (one
    // whose token no longer matches, e.g. because the null-id branch above bumped the token
    // on a deselect) can still be in flight for this same workspace id: deselect-then-
    // reselect the same workspace fast enough and an id-only match would hand back that
    // stale promise, which then fails its own `token === requestToken` check, assigns no
    // projection, and leaves the page on the empty state for a workspace that has data.
    if (inFlight && inFlight.workspaceId === id && inFlight.token === requestToken) {
      return inFlight.promise;
    }

    const token = ++requestToken;
    isLoading.value = true;
    loadFailed.value = false;

    const promise = (async () => {
      try {
        const result = await getWorkspaceProjectionUseCase.execute(id);
        if (token !== requestToken) {
          return;
        } // superseded by a newer load
        projection.value = result;
      } catch {
        if (token !== requestToken) {
          return;
        } // superseded by a newer load
        loadFailed.value = true; // AxiosErrorHandler already notified
      } finally {
        if (token === requestToken) {
          isLoading.value = false;
        }
        // Monotonic: once any load attempt has settled, the pristine "not loaded yet" state
        // is over for good — subsequent selections gate their own spinner via `isLoading`,
        // not this flag.
        hasLoaded.value = true;
        // Only the call that created the current `inFlight` entry may clear it — a stale
        // ping-pong (w-1 -> w-2 -> w-1) can share `workspaceId` with a newer generation's
        // entry, so identity is keyed on `token`, not the string id.
        if (inFlight?.token === token) {
          inFlight = null;
        }
      }
    })();

    inFlight = { workspaceId: id, token, promise };
    return promise;
  };

  watch(workspaceId, load);

  const onCellClick = ({ schemaId, reference }: { schemaId: string; reference: string }): string => {
    const url = buildAnnotationUrl(schemaId, reference);
    if (ANNOTATION_CELL_LINKS_ENABLED) {
      // Guarded off: annotation-mode cannot resolve v2 schema ids yet (see grid-adapter.ts).
      window.location.href = url;
    }
    return url;
  };

  // Wired to `ExtractionsGrid`'s `load-error` emit (see its doc comment): a rejection while
  // building/loading the Perspective table for the current projection is surfaced through
  // this same `loadFailed` flag the page already renders `extractions.loadError` for, so the
  // user is never left staring at a blank, unexplained grid.
  const onGridLoadError = (): void => {
    loadFailed.value = true;
  };

  return { projection, isLoading, loadFailed, hasLoaded, workspaceId, load, onCellClick, onGridLoadError };
};
