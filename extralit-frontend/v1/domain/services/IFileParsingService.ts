import type { TableData } from "../entities/table/TableData";

export interface ParsedEntry {
  reference: string;
  type: string;
  filePaths?: Array<string>;
  [key: string]: any;
}

export interface CSVConfig {
  referenceColumn: string;
  filesColumn?: string;
}

export interface CSVPreviewData {
  columns: Array<string>;
  previewRows: Array<Record<string, any>>;
  rawData: Array<Record<string, any>>;
}

export interface IFileParsingService {
  parseBibTeX(content: string): Promise<TableData>;
  parseCSVForPreview(content: string): Promise<CSVPreviewData>;
  parseCSVWithConfig(rawData: Array<Record<string, any>>, config: CSVConfig): Promise<TableData>;
  readFileContent(file: File): Promise<string>;
  isValidFileType(file: File, validExtensions: Array<string>): boolean;
}
