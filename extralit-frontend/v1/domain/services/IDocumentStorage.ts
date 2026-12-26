import type { Document, Segment } from "../entities/document/Document";

export interface IDocumentStorage {
  set(document: Document): void;
  get(): Document | null;
  setSegments(segments: Array<Segment>, reference?: string): void;
}
