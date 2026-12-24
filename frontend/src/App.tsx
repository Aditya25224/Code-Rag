import { useState, useEffect } from "react";
import ReactMarkdown from "react-markdown";
import { Prism as SyntaxHighlighter } from "react-syntax-highlighter";
import { vscDarkPlus } from "react-syntax-highlighter/dist/esm/styles/prism";
import {
  Sparkles, GitBranch, Plus, Loader2, Send, FileCode2,
  ExternalLink, ChevronDown, Copy, Code2, Terminal, Layers, ArrowUpRight,
  Trash2
} from "lucide-react";
import { ingestRepo, listRepos, queryRepo } from "./api";

type Citation = { file_path: string; start_line: number; end_line: number; scope_breadcrumb: string; code: string; github_url: string };
type Msg = { role: "user" | "assistant"; text: string; citations?: Citation[] };

function formatRepoName(repoId: string): string {
  let s = repoId.replace(/^repo_/, "").replace(/_git_hybrid$/, "").replace(/_hybrid$/, "").replace(/_git$/, "");
  s = s.replace(/[_-]+/g, " ").trim();
  return s.replace(/\b\w/g, (c) => c.toUpperCase()) || repoId;
}

export default function App() {
  const [repos, setRepos] = useState<Record<string, { repo_id: string }>>({});
  const [active, setActive] = useState<string>("");
  const [url, setUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [tree, setTree] = useState<string[]>([]);
  const [toast, setToast] = useState<string>("");
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [querying, setQuerying] = useState(false);
  const [topK, setTopK] = useState(6);
  const [openCite, setOpenCite] = useState<Record<string, boolean>>({});

  const refresh = async () => {
    const r = await listRepos();
    setRepos(r);
    if (!active && Object.keys(r).length) setActive(Object.keys(r)[0]);
  };
  useEffect(() => { refresh(); }, []);

  const ingest = async () => {
    if (!url) return;
    setLoading(true);
    try {
      const res = await ingestRepo(url);
      setToast(`Indexed ${res.files_parsed} files · ${res.chunks_indexed} chunks`);
      setTree(res.repo_tree || []);
      setActive(res.repo_id);
      await refresh();
    } catch (e: any) {
      setToast(e.message);
    } finally {
      setLoading(false);
    }
  };

  const ask = async (q: string) => {
    if (!q || !active) return;
    setMsgs((m) => [...m, { role: "user", text: q }]);
    setInput("");
    setQuerying(true);
    try {
      const res = await queryRepo(active, q, topK);
      setMsgs((m) => [...m, { role: "assistant", text: res.answer, citations: res.citations }]);
    } catch (e: any) {
      setMsgs((m) => [...m, { role: "assistant", text: `Error: ${e.message}` }]);
    } finally {
      setQuerying(false);
    }
  };

  const copy = (t: string) => navigator.clipboard?.writeText(t);

  const starters = [
    { q: "How is routing handled?", hint: "Trace Request Flow", icon: GitBranch },
    { q: "Explain the main entry point", hint: "Bootstrap & Init", icon: Terminal },
    { q: "What are the core classes and how do they interact?", hint: "Architecture", icon: Layers },
  ];

  return (
    <div className="h-screen w-screen overflow-hidden flex bg-[#09090b] text-zinc-200">
      <aside className="w-72 shrink-0 border-r border-zinc-800/80 bg-[#0f0f12] flex flex-col justify-between">
        <div className="p-4 flex items-center gap-2 border-b border-zinc-800/80">
          <div className="h-8 w-8 rounded-lg bg-emerald-500/15 border border-emerald-500/30 flex items-center justify-center">
            <Code2 size={16} className="text-emerald-400" />
          </div>
          <span className="font-semibold text-zinc-100">Code RAG</span>
        </div>
        <div className="p-4 space-y-2">
          <input value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://github.com/..." className="w-full bg-zinc-900/70 border border-zinc-800 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-emerald-500/60" />
          <button onClick={ingest} disabled={loading} className="w-full mt-2 bg-emerald-600 hover:bg-emerald-500 px-3 py-2 rounded-lg text-sm font-medium disabled:opacity-50 flex items-center justify-center gap-1">
            {loading ? <Loader2 size={14} className="animate-spin" /> : <Plus size={14} />}
            {loading ? "Indexing..." : "Ingest Repository"}
          </button>
          {toast && <div className="text-xs text-zinc-400 truncate">{toast}</div>}
        </div>
        <div className="px-4 text-[11px] text-zinc-500 uppercase tracking-wider">Repositories</div>
        <div className="flex-1 overflow-auto px-2 py-2 space-y-1">
          {Object.keys(repos).map((r) => (
            <button key={r} onClick={() => setActive(r)} className={`w-full text-left text-sm px-3 py-2 rounded-lg flex items-center gap-2 ${active === r ? "bg-emerald-500/10 text-emerald-300 border border-emerald-500/30" : "hover:bg-zinc-900/60 text-zinc-300"}`}>
              <GitBranch size={14} className="shrink-0" />
              <span className="truncate">{formatRepoName(r)}</span>
            </button>
          ))}
        </div>
        {tree.length > 0 && (
          <details className="px-4 text-xs text-zinc-400">
            <summary className="cursor-pointer flex items-center gap-1"><ChevronDown size={12} /> File tree ({tree.length})</summary>
            <div className="max-h-32 overflow-auto mt-2 space-y-0.5">{tree.map((f) => <div key={f} className="truncate font-mono text-[11px]">{f}</div>)}</div>
          </details>
        )}
        <div className="p-4 border-t border-zinc-800/80 space-y-2">
          <div className="flex items-center gap-2 text-xs text-zinc-400">
            <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
            Backend Online
          </div>
          <div className="flex flex-wrap gap-1.5">
            <span className="px-2 py-0.5 text-[10px] rounded-full bg-zinc-900/70 border border-zinc-800 text-zinc-400">Hybrid (Dense + BM25)</span>
            <span className="px-2 py-0.5 text-[10px] rounded-full bg-zinc-900/70 border border-zinc-800 text-zinc-400">Qdrant</span>
            <span className="px-2 py-0.5 text-[10px] rounded-full bg-zinc-900/70 border border-zinc-800 text-zinc-400">Gemini 3.5</span>
          </div>
        </div>
      </aside>

      <main className="min-w-0 flex-1 flex flex-col">
        <header className="border-b border-zinc-800/80 px-6 py-3 flex items-center justify-between">
          <div className="flex items-center gap-3">
            {active && (
              <span className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/30 text-sm">
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 animate-pulse" />
                <span className="font-semibold text-emerald-300">{formatRepoName(active)}</span>
              </span>
            )}
            {msgs.length > 0 && (
              <button onClick={() => setMsgs([])} className="text-zinc-500 hover:text-zinc-200 flex items-center gap-1 text-xs">
                <Trash2 size={13} /> Clear Chat
              </button>
            )}
          </div>
          <div className="flex items-center gap-1 bg-zinc-900/70 border border-zinc-800 rounded-lg p-1" title="Number of code chunks retrieved from Qdrant per query">
            {([{ label: "Fast", val: 4 }, { label: "Balanced", val: 6 }, { label: "Deep", val: 10 }] as const).map((p) => (
              <button key={p.val} onClick={() => setTopK(p.val)} className={`px-3 py-1 rounded-md text-xs font-medium transition ${topK === p.val ? "bg-emerald-500/15 text-emerald-300 border border-emerald-500/40" : "text-zinc-400 hover:text-zinc-200"}`}>
                {p.label} ({p.val})
              </button>
            ))}
          </div>
        </header>

        <div className="flex-1 overflow-auto">
          {msgs.length === 0 ? (
            <div className="relative min-h-full flex flex-col items-center justify-center px-6 py-12 dotgrid">
              <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top,rgba(16,185,129,0.08),transparent_60%)] pointer-events-none" />
              <div className="relative text-center max-w-2xl">
                <div className="mx-auto h-14 w-14 rounded-2xl bg-emerald-500/10 border border-emerald-500/30 flex items-center justify-center mb-5 shadow-[0_0_40px_-10px_rgba(16,185,129,0.5)]">
                  <Sparkles size={24} className="text-emerald-400" />
                </div>
                <h2 className="text-3xl font-bold tracking-tight text-white mb-2">{active ? formatRepoName(active) : "Select a repository"}</h2>
                <p className="text-sm text-zinc-400 mb-8">Ask architectural questions, trace functions, or jump straight to source lines.</p>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  {starters.map((s) => {
                    const Icon = s.icon;
                    return (
                      <button key={s.q} onClick={() => ask(s.q)} className="group text-left bg-zinc-900/70 border border-zinc-800 hover:border-emerald-500/50 rounded-xl p-4 transition flex flex-col justify-between min-h-[110px] relative">
                        <ArrowUpRight size={14} className="absolute top-3 right-3 text-zinc-600 group-hover:translate-x-0.5 group-hover:-translate-y-0.5 group-hover:text-emerald-400 transition" />
                        <div className="flex items-center gap-2 text-emerald-400 mb-2"><Icon size={14} /> <span className="text-[11px] uppercase tracking-wider text-zinc-500">{s.hint}</span></div>
                        <div className="text-sm text-zinc-200 group-hover:text-white">{s.q}</div>
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>
          ) : (
            <div className="max-w-3xl mx-auto w-full px-6 py-8 space-y-8">
              {msgs.map((m, i) => (
                <div key={i} className={m.role === "user" ? "flex justify-end" : ""}>
                  <div className="max-w-3xl">
                    <div className={`text-[11px] uppercase tracking-wider mb-1.5 ${m.role === "user" ? "text-right text-indigo-300" : "text-emerald-400"}`}>
                      {m.role === "user" ? "You" : "Code RAG"}
                    </div>
                    <div className={`rounded-2xl px-5 py-4 ${m.role === "user" ? "bg-emerald-600/90 text-white" : "bg-zinc-900/70 border border-zinc-800/80"}`}>
                      <div className={m.role === "assistant" ? "font-sans text-[15px] leading-7 text-zinc-200 prose prose-invert max-w-none" : ""}>
                        <ReactMarkdown components={{
                          code({ className, children }) {
                            const match = /language-(\w+)/.exec(className || "");
                            return match
                              ? <SyntaxHighlighter style={vscDarkPlus} language={match[1]} customStyle={{ margin: 0, borderRadius: 8, fontSize: 13 }} >{String(children).replace(/\n$/, "")}</SyntaxHighlighter>
                              : <code className="font-mono text-[13px] px-1.5 py-0.5 rounded bg-zinc-800/90 text-emerald-300 border border-zinc-700/60">{children}</code>;
                          },
                          p: ({ children }) => <p className="mb-3 last:mb-0">{children}</p>,
                          ul: ({ children }) => <ul className="list-disc pl-5 mb-3 space-y-1">{children}</ul>,
                          ol: ({ children }) => <ol className="list-decimal pl-5 mb-3 space-y-1">{children}</ol>,
                          h1: ({ children }) => <h1 className="text-xl font-semibold text-zinc-100 mt-4 mb-2">{children}</h1>,
                          h2: ({ children }) => <h2 className="text-lg font-semibold text-zinc-100 mt-4 mb-2">{children}</h2>,
                          h3: ({ children }) => <h3 className="text-base font-semibold text-zinc-100 mt-3 mb-1">{children}</h3>,
                          strong: ({ children }) => <strong className="font-semibold text-zinc-100">{children}</strong>,
                        }}>{m.text}</ReactMarkdown>
                      </div>
                    </div>
                    {m.citations && m.citations.length > 0 && (
                      <div className="mt-3">
                        <div className="text-[11px] uppercase tracking-wider text-zinc-500 mb-2">Sources ({m.citations.length})</div>
                        <div className="space-y-2">
                          {m.citations.map((c, j) => {
                            const key = `${i}-${j}`;
                            const open = !!openCite[key];
                            return (
                              <div key={j} className="bg-zinc-900/60 border border-zinc-800/80 rounded-lg overflow-hidden">
                                <button onClick={() => setOpenCite((s) => ({ ...s, [key]: !open }))} className="w-full flex items-center gap-2 px-3 py-2 text-left hover:bg-zinc-900/80">
                                  <FileCode2 size={14} className="text-emerald-400 shrink-0" />
                                  <span className="font-mono text-xs text-zinc-300 truncate flex-1">{c.file_path}</span>
                                  <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-zinc-800 text-emerald-300 border border-zinc-700/60 shrink-0">L{c.start_line}-L{c.end_line}</span>
                                  {c.scope_breadcrumb && <span className="text-[10px] text-zinc-500 truncate max-w-[120px]">{c.scope_breadcrumb}</span>}
                                  <ChevronDown size={14} className={`text-zinc-500 transition ${open ? "rotate-180" : ""}`} />
                                </button>
                                {open && (
                                  <div className="border-t border-zinc-800/80">
                                    <div className="flex items-center justify-between px-3 py-1.5 bg-zinc-900/80">
                                      <span className="text-[10px] text-zinc-500">snippet</span>
                                      <div className="flex items-center gap-2">
                                        <button onClick={() => copy(c.code)} className="text-zinc-400 hover:text-zinc-200 flex items-center gap-1 text-[11px]"><Copy size={12} /> Copy</button>
                                        <a href={c.github_url} target="_blank" rel="noreferrer" className="text-emerald-400 hover:text-emerald-300 flex items-center gap-1 text-[11px]"><ExternalLink size={12} /> GitHub</a>
                                      </div>
                                    </div>
                                    <SyntaxHighlighter style={vscDarkPlus} language="typescript" customStyle={{ margin: 0, fontSize: 12, maxHeight: 280 }}>{c.code}</SyntaxHighlighter>
                                  </div>
                                )}
                              </div>
                            );
                          })}
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              ))}
              {querying && (
                <div className="flex items-center gap-3 text-zinc-400 text-sm">
                  <Loader2 size={16} className="animate-spin text-emerald-400" />
                  <div className="flex-1 h-2 rounded shimmer bg-zinc-800/60" />
                </div>
              )}
            </div>
          )}
        </div>

        <div className="border-t border-zinc-800/80 p-4">
          <div className="max-w-3xl mx-auto">
            <div className="flex items-center gap-2 bg-zinc-900/90 border border-zinc-800 rounded-xl px-3 py-2 focus-within:border-emerald-500/60 ring-1 ring-white/5 transition">
              <input value={input} onChange={(e) => setInput(e.target.value)} onKeyDown={(e) => e.key === "Enter" && ask(input)} placeholder="Ask about the codebase…" className="flex-1 bg-transparent outline-none text-sm text-zinc-200 placeholder:text-zinc-500" />
              <button onClick={() => ask(input)} className="h-8 w-8 rounded-lg bg-emerald-600 hover:bg-emerald-500 flex items-center justify-center text-white">
                <Send size={14} />
              </button>
            </div>
            <div className="text-[10px] text-zinc-600 mt-1.5 flex items-center gap-1">
              <kbd className="px-1.5 py-0.5 text-[11px] font-mono bg-zinc-900 border border-zinc-800 rounded text-zinc-400">↵ Enter</kbd> to send
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}