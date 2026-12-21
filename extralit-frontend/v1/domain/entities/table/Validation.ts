export type ColumnsConsistencyCheck = {
  columns_a?: Array<string>;
  columns_b?: Array<string>;
  columns_target?: Array<string>;
  columns_lower?: Array<string>;
  columns_upper?: Array<string>;
  or_equal?: Array<boolean>;
};

export type MultiselectCheck = {
  delimiter?: string;
  isin?: Array<string>;
};

export type SuggestionCheck =
  | Array<string>
  | {
      [columnName: string]:
        | Record<string, unknown>
        | {
            [otherColumnName: string]: [otherColumnValue: string];
          };
    };

export type Checks = {
  check_less_than?: ColumnsConsistencyCheck;
  check_greater_than?: ColumnsConsistencyCheck;
  check_between?: ColumnsConsistencyCheck;
  isin?: SuggestionCheck;
  suggestion?: SuggestionCheck;
  multiselect?: MultiselectCheck;
};

export type SchemaColumns = {
  [columnName: string]: {
    required: boolean;
    description: string;
    dtype: string;
    nullable: boolean;
    unique: boolean;
    checks: Checks;
  };
};

export type SchemaIndexColumns = {
  name: string;
  required: boolean;
  description: string;
  dtype: string;
  nullable: boolean;
  unique: boolean;
  checks: any;
};

export interface ValidationSchema {
  name: string;
  columns: SchemaColumns;
  index: Array<SchemaIndexColumns>;
  checks?: Checks;
}

export type Validator =
  | string
  | CallableFunction
  | { type: (cell: any, value: string, parameters: any) => boolean; parameters?: any };
export type Validators = Record<string, Array<Validator>>;
