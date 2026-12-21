import type { Dictionary } from "../entities/common/Params";

export interface RouterService {
  getQuery(): Dictionary<string | Array<string | null>>;
  go(where: string, params: { external: boolean; newWindow: boolean }): void;
}
