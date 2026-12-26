// jest-mock-extended (used by @codescouts/test/jest) lazily calls jest.fn();
// alias the jest global to vitest's vi so the mock factory works under Vitest.
(globalThis as any).jest ??= vi;

import { mock } from "@codescouts/test/jest";
import type { IOAuthRepository } from "../services/IOAuthRepository";
import type { IAuthService } from "../services/IAuthService";
import type { IUserRepository } from "../services/IUserRepository";
import { OAuthLoginUseCase } from "./oauth-login-use-case";
import { LoadUserUseCase } from "./load-user-use-case";

describe("OAuthLoginUseCase should", () => {
  test("logout user before call the login on backend", async () => {
    const auth = mock<IAuthService>();
    const oauthRepository = mock<IOAuthRepository>();
    const loadUserUseCase = new LoadUserUseCase(auth, mock<IUserRepository>());

    (oauthRepository.login as any).mockRejectedValue(new Error("FAKE"));

    const useCase = new OAuthLoginUseCase(auth, oauthRepository, loadUserUseCase);

    try {
      await useCase.login("huggingface", null);
    } catch {
      expect(auth.logout).toHaveBeenCalledTimes(1);
    }
  });

  test("call the backend after logout", async () => {
    const auth = mock<IAuthService>();
    const oauthRepository = mock<IOAuthRepository>();
    const loadUserUseCase = new LoadUserUseCase(auth, mock<IUserRepository>());

    const useCase = new OAuthLoginUseCase(auth, oauthRepository, loadUserUseCase);

    await useCase.login("huggingface", null);

    expect(oauthRepository.login).toHaveBeenCalledWith("huggingface", null);
  });

  test("save token if the token is defined", async () => {
    const auth = mock<IAuthService>();
    const oauthRepository = mock<IOAuthRepository>();
    const loadUserUseCase = new LoadUserUseCase(auth, mock<IUserRepository>());

    (oauthRepository.login as any).mockResolvedValue("FAKE_TOKEN");

    const useCase = new OAuthLoginUseCase(auth, oauthRepository, loadUserUseCase);

    await useCase.login("huggingface", null);

    expect(auth.setUserToken).toHaveBeenCalledWith("FAKE_TOKEN");
  });

  test("no save token if the token is not defined", async () => {
    const auth = mock<IAuthService>();
    const oauthRepository = mock<IOAuthRepository>();
    const loadUserUseCase = new LoadUserUseCase(auth, mock<IUserRepository>());

    (oauthRepository.login as any).mockResolvedValue("");

    const useCase = new OAuthLoginUseCase(auth, oauthRepository, loadUserUseCase);

    await useCase.login("huggingface", null);

    expect(auth.setUserToken).toHaveBeenCalledTimes(0);
  });
});
