import { useResolve } from "ts-injecty";
import { onMounted, ref } from "vue";
import type { OAuthProvider } from "~/v1/domain/entities/oauth/OAuthProvider";
import type { ProviderType } from "~/v1/domain/entities/oauth/OAuthProvider";
import { OAuthLoginUseCase } from "~/v1/domain/usecases/oauth-login-use-case";

export const useOAuthLoginViewModel = () => {
  const oauthLogin = useResolve(OAuthLoginUseCase);
  const providers = ref<Array<OAuthProvider>>([]);

  onMounted(() => {
    void loadProviders();
  });

  const loadProviders = async () => {
    providers.value = await oauthLogin.getProviders();
  };

  const authorize = (provider: ProviderType) => {
    oauthLogin.authorize(provider);
  };

  return {
    providers,
    authorize,
  };
};
