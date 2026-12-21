interface RatingSetting {
  type: "rating";
  options: Array<{
    value: number;
  }>;
}
interface TextSetting {
  type: "text";
  use_markdown: boolean;
  use_table: boolean;
}
interface RankingSetting {
  type: "ranking";
  options: Array<{
    description?: string;
    text: string;
    value: string;
  }>;
}
interface MultiSelectionSetting {
  type: "multi_label_selection";
  visible_options: number;
  options: Array<{
    description?: string;
    text: string;
    value: string;
  }>;
}
interface SingleSelectionSetting {
  type: "label_selection";
  options: Array<{
    description?: string;
    text: string;
    value: string;
  }>;
}

interface SpanSetting {
  type: "span";
  options: Array<{
    description?: string;
    text: string;
    value: string;
  }>;
  allow_overlapping: boolean;
  allow_character_annotation: boolean;
  field: string;
}

interface TableSetting {
  type: "table";
}

export interface BackendQuestion {
  id: string;
  description?: string;
  name: string;
  title: string;
  required: boolean;
  settings:
    | TextSetting
    | MultiSelectionSetting
    | SingleSelectionSetting
    | RatingSetting
    | RankingSetting
    | SpanSetting
    | TableSetting;
}
