import type { Class } from "ts-injecty";
import Container, { register } from "ts-injecty";

export const useResolveMock = <T>(ctor: Class<T>, mocked: object) => {
  Container.register([register(ctor.name).withImplementation(mocked).build()]);
};
