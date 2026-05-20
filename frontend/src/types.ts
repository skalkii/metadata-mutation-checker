// Mirror of backend/app/models.py — keep in sync when adding fields.
// The backend is the source of truth; if these drift, the JSON download
// will deserialize to `unknown` and the UI will silently miss values.

export type Severity = "Low" | "Medium" | "High";
export type RiskLevel = "Low" | "Medium" | "High";

export interface Finding {
  rule_id: string;
  title: string;
  severity: Severity;
  confidence: number;
  explanation: string;
  category: string;
}

export interface ExtractedMetadata {
  file_name: string;
  file_size_bytes: number;
  file_type: string;
  pdf_version: string | null;
  created_date: string | null;
  modified_date: string | null;
  created_date_raw: string | null;
  modified_date_raw: string | null;
  author: string | null;
  creator: string | null;
  producer: string | null;
  title: string | null;
  subject: string | null;
  keywords: string | null;
  page_count: number | null;
  encrypted: boolean | null;
  has_xmp: boolean;
  has_incremental_updates: boolean | null;
  xmp_metadata: Record<string, unknown> | null;
}

export interface MetadataReport {
  document_name: string;
  file_type: string;
  metadata_risk_score: number;
  metadata_risk_level: RiskLevel;
  summary: string;
  extracted_metadata: ExtractedMetadata;
  findings: Finding[];
  recommended_action: string;
}
