/**
 * Frontend component types for import functionality
 * Backend API types are imported from ~/v1/domain/entities/import/ImportAnalysis.ts
 */

import type { ImportStatus, DocumentMetadata } from "~/v1/domain/entities/import/ImportAnalysis";
import type { TableData } from "~/v1/domain/entities/table/TableData";

// Re-export commonly used backend types for convenience
export type {
  FieldType,
  ImportStatus,
  DocumentCreate,
  FileInfo,
  DocumentMetadata,
  ImportAnalysisRequest,
  DocumentImportAnalysis,
  ImportSummary,
  ImportAnalysisResponse,
  ImportHistoryCreate,
  ImportHistoryResponse,
} from "~/v1/domain/entities/import/ImportAnalysis";
export type { CellComponent } from "tabulator-tables";

export interface PdfFileInfo {
  filename: string;
  path: string;
  size: number;
  matched: boolean;
  matchedReference?: string;
  confidence?: number;
}

// PDF upload data
export interface PdfUploadData {
  matchedFiles: Array<PdfFileInfo>;
  unmatchedFiles: Array<PdfFileInfo>;
  totalFiles: number;
}

// Upload progress tracking (Step 4)
export interface ImportUploadData {
  confirmedDocuments: Record<string, DocumentMetadata>;
  documentActions: Record<string, ImportStatus>; // Track original analysis statuses
  totalBatches: number;
  currentBatch: number;
  jobIds: Record<string, string>;
  completedJobs: number;
  failedJobs: number;
}

// Import result summary interface for accurate count display
export interface ImportResultSummary {
  total: number;
  added: number;
  updated: number;
  skipped: number;
  failed: number;
  fileTotals?: {
    processed: number;
    failed: number;
  };
  errors: Array<{
    reference: string;
    message: string;
  }>;
  importId?: string;
}

// Import confirmation data (Step 3)
export interface ImportConfirmationData {
  confirmedDocuments: Record<string, DocumentMetadata>;
  totalConfirmed: number;
  documentActions: Record<string, ImportStatus>;
  filteredDataframeData: TableData | null;
}

// Table row data for ImportAnalysisTable
export interface AnalysisTableRow {
  reference: string;
  title: string;
  authors: string;
  year: string;
  files: string;
  filePaths: Array<string>; // Array of file paths for this reference
  status: ImportStatus;
  originalStatus: ImportStatus;
  validationErrors: Array<string>;
  canToggle: boolean;
  // Dynamic fields from dataframe
  [key: string]: any;
}

// Column configuration for BaseSimpleTable
export interface TableColumn {
  field: string;
  title: string;
  width?: number;
  minWidth?: number;
  maxWidth?: number;
  frozen?: boolean;
  sortable?: boolean;
  filterable?: boolean;
  headerFilter?: string;
  headerFilterParams?: Record<string, any>;
  formatter?: (cell: any) => string;
  cellClick?: (e: Event, cell: any) => void;
  cellDblClick?: (e: Event, cell: any) => void;
  cssClass?: string;
  resizable?: boolean;
  visible?: boolean;
  editor?: any;
  editorParams?: Record<string, any>;
  validator?: any;
}
