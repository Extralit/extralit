import type { Dictionary } from "../common/Params";

export type ProviderType = "huggingface";
export type OAuthParams = Dictionary<string | Array<string | null>>;
export class OAuthProvider {
  constructor(public readonly name: ProviderType) {}

  get isHuggingFace() {
    return this.name === "huggingface";
  }
}
