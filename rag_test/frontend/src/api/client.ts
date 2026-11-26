import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
  timeout: 60000,
});

// ============================================================
// 类型定义
// ============================================================

export interface SourceDocument {
  content: string;
  score: number;
  source_url: string;
  title: string;
  category: string;
}

export interface EngineResponse {
  answer: string;
  sources: SourceDocument[];
  latency_ms: number;
  tokens_used: number;
  engine: string;
}

export interface ChatResponse {
  query: string;
  answer: string;
  sources: SourceDocument[];
  latency_ms: number;
  tokens_used: number;
  engine: string;
  note?: string;
  llama_index_response?: EngineResponse;
  langchain_response?: EngineResponse;
}

export interface DocumentInfo {
  id: string;
  filename: string;
  title: string;
  category: string;
  source_url: string;
  chunks_count: number;
  text_length: number;
  crawl_time: string;
}

export interface SystemStatus {
  vectorstore: {
    total_chunks: number;
    categories: Record<string, number>;
  };
  engines: Record<string, string>;
  llm: {
    model: string;
    embedding: string;
  };
  version: string;
}

// ============================================================
// API 方法
// ============================================================

export async function sendChat(
  query: string,
  engine: 'gateway' | 'llama_index' | 'langchain' | 'both' = 'gateway',
  sessionId: string = 'default',
  topK: number = 5,
  categoryFilter?: string,
): Promise<ChatResponse> {
  const { data } = await api.post('/chat', {
    query,
    engine,
    session_id: sessionId,
    top_k: topK,
    category_filter: categoryFilter,
  });
  return data;
}

export async function clearSession(sessionId: string, engine: string = 'both') {
  await api.post(`/chat/clear/${sessionId}?engine=${engine}`);
}

export async function getStatus(): Promise<SystemStatus> {
  const { data } = await api.get('/status');
  return data;
}

export async function getDocuments(
  category?: string,
  page: number = 1,
  pageSize: number = 50,
) {
  const params: Record<string, any> = { page, page_size: pageSize };
  if (category) params.category = category;
  const { data } = await api.get('/docs', { params });
  return data;
}

export async function getDocStats() {
  const { data } = await api.get('/docs/stats');
  return data;
}

export async function triggerCrawl(full: boolean = false) {
  const { data } = await api.post('/docs/crawl', null, { params: { full } });
  return data;
}

export async function triggerReindex() {
  const { data } = await api.post('/docs/reindex');
  return data;
}

export async function compareQuery(query: string, topK: number = 5) {
  const { data } = await api.post('/compare/query', { query, top_k: topK });
  return data;
}

export async function runBenchmark() {
  const { data } = await api.post('/compare/benchmark');
  return data;
}
