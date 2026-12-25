// Mirrors backend Pydantic contracts (app/schemas). Keep in sync with the API.

export interface ErrorDetail {
  code: string;
  message: string;
  details?: Record<string, unknown>;
}

export interface APIResponse<T> {
  status: "success" | "error";
  data: T | null;
  error: ErrorDetail | null;
  request_id: string;
}

export interface Source {
  chunk_id: string;
  document_id: string | null;
  filename: string | null;
  chunk_index: number | null;
  page_number: number | null;
  score: number;
  content: string;
  source_type?: string | null;
  media_path?: string | null;
}

export interface QueryStages {
  rewrite_applied: boolean;
  hyde_applied: boolean;
}

export interface QueryResult {
  answer: string;
  sources: Source[];
  latency_ms: number;
  llm_provider: string;
  stages: QueryStages;
}

export interface QueryRequest {
  pipeline_id: string;
  q: string;
  top_k?: number;
  mode?: "fast" | "agentic";
  options?: { rewrite?: "off" | "on"; hyde?: "off" | "on" };
}

export interface Pipeline {
  id: string;
  name: string;
  description: string | null;
  chunking_strategy: string;
  retrieval_method: string;
  llm_judge: string;
  approval_mode: string;
  status: string;
  active_version: string | null;
}

export interface PipelineCreate {
  name: string;
  description?: string;
  chunking_strategy?: string;
  retrieval_method?: string;
  llm_judge?: string;
  approval_mode?: string;
  config?: Record<string, unknown>;
}

export interface DocumentRecord {
  id: string;
  filename: string;
  file_size: number;
  status: string;
  chunk_count: number;
  error: string | null;
  mime_type: string | null;
  created_at: string | null;
}

export interface IngestResult {
  document_id: string;
  status: string;
  storage_path: string;
}

export interface JobStatus {
  job_id: string;
  status: string;
  chunk_count: number;
  error: string | null;
}

export interface RunSummary {
  run_id: string;
  status: string | null;
  triggered_by: string | null;
  created_at: string | null;
  unified_score: number | null;
  deploy_eligible: boolean;
}

export interface EvaluateResult {
  job_id: string;
  run_id: string;
  golden_set_id: string;
  status: string;
}

export interface RagasScores {
  context_precision: number | null;
  context_recall: number | null;
  answer_faithfulness: number | null;
  answer_relevancy: number | null;
}

export interface EvaluationResult {
  run_id: string;
  golden_set_id: string;
  unified_score: number;
  retrieval_score: number;
  quality_score: number;
  faithfulness_score: number;
  latency_penalty: number;
  cost_penalty: number;
  ragas: RagasScores;
  ragas_scorer: string;
  adversarial_pass_rate: number | null;
  deploy_eligible: boolean;
  diagnosis: string[];
  judge_reasoning: string | null;
}

export interface Experiment {
  id: string;
  run_id: string;
  variant_config: Record<string, unknown>;
  approval_tier: string | null;
  approval_status: string;
  improvement_type: string | null;
}

export interface DeploymentOut {
  id: string;
  pipeline_id: string;
  status: string;
  strategy: string;
  unified_score: number;
  previous_deployment: string | null;
}

export interface Connector {
  id: string;
  organization_id: string;
  pipeline_id: string;
  name: string;
  type: "s3" | "web" | "google_drive" | "notion" | "dropbox" | "onedrive" | "sharepoint";
  config: Record<string, any>;
  status: "active" | "paused" | "error";
  last_synced_at: string | null;
  sync_interval_minutes: number;
  auth_url?: string | null;
  oauth_state?: string | null;
  created_at: string;
  updated_at: string;
}

export interface ConnectorCreate {
  name: string;
  type: string;
  pipeline_id: string;
  config: Record<string, any>;
  sync_interval_minutes?: number;
}

export interface ConnectorUpdate {
  name?: string;
  config?: Record<string, any>;
  sync_interval_minutes?: number;
  status?: "active" | "paused" | "error";
}
