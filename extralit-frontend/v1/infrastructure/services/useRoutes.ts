import type { Dataset } from "~/v1/domain/entities/dataset/Dataset";

type KindOfParam =
  | "status"
  | "page"
  | "search"
  | "metadata"
  | "sort"
  | "response"
  | "suggestion"
  | "similarity"
  | "tab";

type QueryParam = {
  key: KindOfParam;
  value: string;
  encode?: boolean;
};

export const ROUTES = {
  index: "/",
  signIn: "/sign-in",
  annotationPage: (datasetId: string) => `/dataset/${datasetId}/annotation-mode`,
  settings: (id: string) => `/dataset/${id}/settings`,
  importDatasetFromHub: (id: string) => `/new/hf/${encodeURIComponent(id)}`,
  importConfiguration: (importId: string) => `/new/import/${importId}`,
};

export const useRoutes = () => {
  const router = useRouter();
  const route = useRoute();

  const getPreviousRoute = (): string => {
    // Nuxt 2's context.from is unavailable in Nuxt 4; the previous route is
    // tracked by vue-router's history state (the "back" entry).
    return (router.options.history.state.back as string) ?? "";
  };

  const previousRouteMatchWith = (value: string): boolean => {
    const previousRoute = getPreviousRoute();
    const currentRoute = route.fullPath;

    if (previousRoute !== currentRoute) {
      return previousRoute.includes(value);
    }

    return false;
  };

  const getDatasetLink = ({ id }: Dataset): string => {
    return ROUTES.annotationPage(id);
  };

  const goToFeedbackTaskAnnotationPage = (datasetId: string) => {
    void router.push(ROUTES.annotationPage(datasetId));
  };

  const goToSetting = (id: string) => {
    void router.push(ROUTES.settings(id));
  };

  const goToImportDatasetFromHub = (id: string) => {
    void router.push(ROUTES.importDatasetFromHub(id));
  };

  const goToImportConfiguration = (importId: string) => {
    void router.push(ROUTES.importConfiguration(importId));
  };

  const goToHome = () => {
    void router.push(ROUTES.index);
  };

  const goToSignIn = () => {
    void router.push(ROUTES.signIn);
  };

  const setQueryParams = async (...params: Array<QueryParam>) => {
    const actualQuery = route.query;
    const funcToUse = Object.keys(actualQuery).length ? "push" : "replace";
    let newQuery = {};

    params.forEach(({ key, value }) => {
      if (!value) {
        return;
      }

      newQuery = {
        ...newQuery,
        [key]: encodeURIComponent(value),
      };
    });

    await router[funcToUse]({
      path: route.path,
      query: {
        ...newQuery,
      },
    });
  };

  const setQueryParamsVirtually = (...params: Array<QueryParam>) => {
    let newQuery = {};

    params.forEach(({ key, value }) => {
      if (!value) {
        return;
      }

      newQuery = {
        ...newQuery,
        [key]: encodeURIComponent(value),
      };
    });

    const url = new URL(window.location.href);
    url.search = new URLSearchParams(newQuery).toString();

    window.history.replaceState(null, "", url.toString());
  };

  const getQueryParams = <T>(key: KindOfParam): T => {
    const value = route.query[key] as string;
    if (!value) {
      return;
    }

    return decodeURIComponent(value) as T;
  };

  const getParams = () => {
    return route.params;
  };

  const go = (
    where: string,
    params: { external: boolean; newWindow: boolean } = {
      external: false,
      newWindow: false,
    }
  ) => {
    if (params.external) {
      if (params.newWindow) {
        window.open(where);
      } else {
        window.location.href = where;
      }
    } else {
      void router.push(where);
    }
  };

  const getQuery = () => {
    return route.query;
  };

  const goBack = () => {
    router.go(-1);
  };

  return {
    go,
    goBack,
    goToSignIn,
    getQuery,
    goToImportDatasetFromHub,
    goToImportConfiguration,
    goToFeedbackTaskAnnotationPage,
    goToHome,
    goToSetting,
    getDatasetLink,
    setQueryParams,
    setQueryParamsVirtually,
    getQueryParams,
    getParams,
    getPreviousRoute,
    previousRouteMatchWith,
    watchBrowserNavigation: (callBack: () => void) => {
      window.addEventListener("popstate", callBack);
    },
  };
};
