import type {
  APIResponse,
  DocumentRecord,
  EvaluateResult,
  EvaluationResult,
  Experiment,
  IngestResult,
  JobStatus,
  Pipeline,
  PipelineCreate,
  QueryRequest,
  QueryResult,
  RunSummary,
  Connector,
  ConnectorCreate,
  ConnectorUpdate,
} from "@/lib/types";

const BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1";

class APIError extends Error {
  constructor(
    public code: string,
    message: string,
    public details?: Record<string, unknown>,
  ) {
    super(message);
    this.name = "APIError";
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("authToken");
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }
  }

  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: { ...headers, ...(init?.headers ?? {}) },
  });
  const body = (await res.json()) as APIResponse<T>;
  if (body.status === "error" || !res.ok) {
    const err = body.error;
    throw new APIError(err?.code ?? "ERR_UNKNOWN", err?.message ?? "Request failed", err?.details);
  }
  return body.data as T;
}

async function upload<T>(path: string, formData: FormData): Promise<T> {
  const headers: Record<string, string> = {};
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("authToken");
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }
  }

  const res = await fetch(`${BASE}${path}`, {
    method: "POST",
    body: formData,
    headers,
  });
  const body = (await res.json()) as APIResponse<T>;
  if (body.status === "error" || !res.ok) {
    const err = body.error;
    throw new APIError(err?.code ?? "ERR_UNKNOWN", err?.message ?? "Upload failed", err?.details);
  }
  return body.data as T;
}

export const fetcher = <T>(path: string) => request<T>(path);

export const api = {
  health: () => fetch(`${BASE.replace("/api/v1", "")}/health`).then((r) => r.json()),

  listPipelines: () => request<Pipeline[]>("/pipelines"),
  createPipeline: (body: PipelineCreate) =>
    request<Pipeline>("/pipelines", { method: "POST", body: JSON.stringify(body) }),
  getPipeline: (id: string) => request<Pipeline>(`/pipelines/${id}`),
  deletePipeline: (id: string) =>
    request<{ id: string; deleted: boolean }>(`/pipelines/${id}`, { method: "DELETE" }),
  updatePipeline: (id: string, body: Partial<PipelineCreate>) =>
    request<Pipeline>(`/pipelines/${id}`, { method: "PUT", body: JSON.stringify(body) }),

  ingest: (pipelineId: string, file: File, sensitive = false) => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("pipeline_id", pipelineId);
    fd.append("sensitive", String(sensitive));
    return upload<IngestResult>("/ingest", fd);
  },
  ingestUrl: (pipelineId: string, url: string, sensitive = false) => {
    return request<IngestResult>("/ingest/url", {
      method: "POST",
      body: JSON.stringify({
        url,
        pipeline_id: pipelineId,
        sensitive,
      }),
    });
  },
  getJob: (documentId: string) => request<JobStatus>(`/jobs/${documentId}`),
  retryJob: (documentId: string) =>
    request<JobStatus>(`/jobs/${documentId}/retry`, { method: "POST" }),
  listDocuments: (pipelineId: string) =>
    request<DocumentRecord[]>(`/ingest/documents?pipeline_id=${pipelineId}`),
  deleteDocument: (documentId: string) =>
    request<{ id: string; deleted: boolean }>(`/ingest/documents/${documentId}`, {
      method: "DELETE",
    }),

  query: (req: QueryRequest) =>
    request<QueryResult>("/query", { method: "POST", body: JSON.stringify(req) }),

  evaluate: (pipelineId: string) =>
    request<EvaluateResult>("/evaluate", {
      method: "POST",
      body: JSON.stringify({ pipeline_id: pipelineId }),
    }),
  getScore: (runId: string) => request<EvaluationResult | { run_id: string; status: string }>(
    `/score/${runId}`,
  ),
  listRuns: (pipelineId: string) => request<RunSummary[]>(`/runs?pipeline_id=${pipelineId}`),
  getDiagnosis: (runId: string) =>
    request<{ run_id: string; diagnosis: string[] }>(`/diagnose/${runId}`),

  listExperiments: (pipelineId: string) =>
    request<Experiment[]>(`/experiments?pipeline_id=${pipelineId}`),
  approveExperiment: (experimentId: string, approve: boolean, reviewerId: string) =>
    request<{ experiment_id: string; approval_status: string }>(`/approve/${experimentId}`, {
      method: "POST",
      body: JSON.stringify({ approve, reviewer_id: reviewerId }),
    }),

  deploy: (pipelineId: string, runId: string) =>
    request<{ id: string; status: string }>("/deploy", {
      method: "POST",
      body: JSON.stringify({ pipeline_id: pipelineId, run_id: runId }),
    }),
  rollback: (pipelineId: string, reason?: string) =>
    request<{ deployment_id: string; status: string }>("/deploy/rollback", {
      method: "POST",
      body: JSON.stringify({ pipeline_id: pipelineId, reason }),
    }),

  listConnectorsByPipeline: (pipelineId: string) =>
    request<Connector[]>(`/connectors/pipeline/${pipelineId}`),
  createConnector: (body: ConnectorCreate) =>
    request<Connector>("/connectors", { method: "POST", body: JSON.stringify(body) }),
  getConnector: (id: string) => request<Connector>(`/connectors/${id}`),
  updateConnector: (id: string, body: ConnectorUpdate) =>
    request<Connector>(`/connectors/${id}`, { method: "PUT", body: JSON.stringify(body) }),
  deleteConnector: (id: string) =>
    request<{ id: string; deleted: boolean }>(`/connectors/${id}`, { method: "DELETE" }),
  triggerConnectorSync: (id: string) =>
    request<{ id: string; sync_triggered: boolean }>(`/connectors/${id}/sync`, { method: "POST" }),
};

export { APIError };
