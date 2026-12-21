import type { OAuthProvider } from "../entities/oauth/OAuthProvider";
import type { OAuthParams, ProviderType } from "../entities/oauth/OAuthProvider";

export interface IOAuthRepository {
  getProviders(): Promise<Array<OAuthProvider>>;

  authorize(provider: ProviderType): void;

  login(provider: ProviderType, oauthParams: OAuthParams): Promise<string>;
}
