import type { Document } from "../entities/document/Document";
import type { DocumentRepository } from "@/v1/infrastructure/repositories/DocumentRepository";

export class GetDocumentsByWorkspaceUseCase {
  constructor(private readonly documentRepository: DocumentRepository) {}

  async execute(workspaceId: string): Promise<Array<Document>> {
    return await this.documentRepository.getDocumentsByWorkspace(workspaceId);
  }
}
