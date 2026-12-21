import type { TableData } from "../entities/table/TableData";
import type { ParsedEntry } from "./IFileParsingService";

export interface FileMatchResult {
  file: File;
  bibEntry: ParsedEntry;
  matchType: string;
  confidence: number;
}

export interface FileMatchingResult {
  matchedFiles: Array<FileMatchResult>;
  unmatchedFiles: Array<File>;
}

export interface IFileMatchingService {
  matchFiles(files: Array<File>, dataframeData: TableData | null): FileMatchingResult;
}
