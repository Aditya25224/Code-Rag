const API = import.meta.env.VITE_API_URL || (import.meta.env.DEV ? "http://localhost:8000" : "");

export async function ingestRepo(repo_url: string) {
  const r = await fetch(`${API}/ingest`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ repo_url }) });
  if (!r.ok) throw new Error((await r.json()).detail || "Ingest failed");
  return r.json();
}
export async function listRepos() {
  const r = await fetch(`${API}/repos`);
  const j = await r.json();
  return j.repositories || {};
}
export async function queryRepo(repo_id: string, question: string, top_k: number) {
  const r = await fetch(`${API}/query`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ repo_id, question, top_k }) });
  if (!r.ok) throw new Error((await r.json()).detail || "Query failed");
  return r.json();
}