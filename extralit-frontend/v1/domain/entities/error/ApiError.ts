type ApiErrorOptions = { message?: string; cause?: unknown };

export class ApiError extends Error {
  constructor(
    public readonly response: string,
    { message = response, cause }: ApiErrorOptions = {}
  ) {
    super(message, { cause });
    this.name = "ApiError";
  }
}
