import React, { useEffect, useState, useCallback } from "react";
import "@/App.css";
import { BrowserRouter, Routes, Route, Link, useNavigate, useParams, useLocation } from "react-router-dom";
import axios from "axios";
import { Toaster, toast } from "sonner";
import {
  ChartBar, Database, GearSix, Play, ArrowLeft,
  CheckCircle, XCircle, Clock, Trash, CaretRight, Lightning, Flask
} from "@phosphor-icons/react";
import {
  RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar,
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Cell
} from "recharts";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Progress } from "@/components/ui/progress";
import { Separator } from "@/components/ui/separator";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Tooltip as UITooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Slider } from "@/components/ui/slider";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

// ─── Metric Card ───
const MetricCard = ({ label, value, threshold, icon }) => {
  const passed = threshold ? value >= threshold : true;
  return (
    <Card data-testid={`metric-${label.toLowerCase().replace(/\s/g, "-")}`} className="bg-white border border-[#E4E4E7] rounded-sm shadow-none card-lift">
      <CardContent className="p-4">
        <div className="flex items-center justify-between mb-2">
          <span className="text-xs font-mono uppercase tracking-[0.2em] text-[#A1A1AA]">{label}</span>
          {threshold && (
            <Badge variant="outline" className={`text-xs rounded-sm ${passed ? "text-[#00875A] border-[#00875A]" : "text-[#DE350B] border-[#DE350B]"}`}>
              {passed ? "PASS" : "FAIL"}
            </Badge>
          )}
        </div>
        <div className="metric-value text-4xl sm:text-5xl text-[#0A0A0B]">
          {typeof value === "number" ? value.toFixed(2) : "—"}
        </div>
        {threshold && (
          <div className="text-xs font-mono text-[#A1A1AA] mt-1">min: {threshold}</div>
        )}
      </CardContent>
    </Card>
  );
};

// ─── Status Badge ───
const StatusBadge = ({ status, passed }) => {
  if (status === "running") return <Badge className="bg-[#FFFAE6] text-[#FF991F] rounded-sm border-0 font-mono text-xs"><Clock size={12} className="mr-1" /> RUNNING</Badge>;
  if (status === "failed") return <Badge className="bg-[#FFEBE6] text-[#DE350B] rounded-sm border-0 font-mono text-xs"><XCircle size={12} className="mr-1" /> ERROR</Badge>;
  if (passed) return <Badge className="bg-[#E3FCEF] text-[#00875A] rounded-sm border-0 font-mono text-xs"><CheckCircle size={12} className="mr-1" /> PASS</Badge>;
  return <Badge className="bg-[#FFEBE6] text-[#DE350B] rounded-sm border-0 font-mono text-xs"><XCircle size={12} className="mr-1" /> FAIL</Badge>;
};

// ─── Sidebar ───
const Sidebar = () => {
  const location = useLocation();
  const links = [
    { to: "/", label: "Dashboard", icon: ChartBar },
    { to: "/demo", label: "Demo RAG", icon: Flask },
    { to: "/runs", label: "Eval Runs", icon: Play },
    { to: "/datasets", label: "Datasets", icon: Database },
    { to: "/config", label: "Thresholds", icon: GearSix },
  ];

  return (
    <aside data-testid="sidebar-nav" className="w-56 bg-white border-r border-[#E4E4E7] min-h-screen flex flex-col">
      <div className="p-4 border-b border-[#E4E4E7]">
        <Link to="/" className="flex items-center gap-2">
          <Lightning size={24} weight="bold" className="text-[#002FA7]" />
          <span className="text-lg font-bold tracking-tight text-[#0A0A0B]">RAG Eval</span>
        </Link>
      </div>
      <nav className="flex-1 p-3">
        {links.map((link) => {
          const active = location.pathname === link.to || (link.to !== "/" && location.pathname.startsWith(link.to));
          const Icon = link.icon;
          return (
            <Link
              key={link.to}
              to={link.to}
              data-testid={`nav-${link.label.toLowerCase().replace(/\s/g, "-")}`}
              className={`flex items-center gap-2.5 px-3 py-2 rounded-sm text-sm mb-0.5 transition-colors duration-150 ${
                active ? "bg-[#002FA7] text-white" : "text-[#52525B] hover:bg-[#F0F0F4] hover:text-[#0A0A0B]"
              }`}
            >
              <Icon size={18} weight={active ? "bold" : "regular"} />
              {link.label}
            </Link>
          );
        })}
      </nav>
      <div className="p-3 border-t border-[#E4E4E7]">
        <div className="text-xs font-mono text-[#A1A1AA] tracking-wider">v1.0.0</div>
      </div>
    </aside>
  );
};

// ─── Dashboard ───
const Dashboard = () => {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  const fetchStats = useCallback(async () => {
    try {
      const { data } = await axios.get(`${API}/stats`);
      setStats(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchStats();
    // Seed sample data if needed
    axios.post(`${API}/seed`).catch(() => {});
  }, [fetchStats]);

  useEffect(() => {
    if (!stats) return;
    const interval = setInterval(fetchStats, 10000);
    return () => clearInterval(interval);
  }, [stats, fetchStats]);

  if (loading) return <div className="p-8 text-[#A1A1AA] font-mono text-sm">Loading dashboard...</div>;
  if (!stats) return <div className="p-8 text-[#DE350B] font-mono text-sm">Failed to load stats</div>;

  const avg = stats.avg_metrics || {};
  const config = { faithfulness_min: 0.85, answer_relevancy_min: 0.80, context_recall_min: 0.75, context_precision_min: 0.75 };

  const radarData = [
    { metric: "Faithfulness", value: avg.avg_faithfulness || 0 },
    { metric: "Relevancy", value: avg.avg_relevancy || 0 },
    { metric: "Recall", value: avg.avg_recall || 0 },
    { metric: "Precision", value: avg.avg_precision || 0 },
  ];

  const barData = (stats.recent_runs || []).slice(0, 10).reverse().map((r) => ({
    name: r.name?.substring(0, 12) || r.id?.substring(0, 8),
    faithfulness: r.metrics?.faithfulness || 0,
    relevancy: r.metrics?.answer_relevancy || 0,
    passed: r.passed,
  }));

  return (
    <div data-testid="dashboard-view" className="p-6 space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-4xl font-black tracking-tighter text-[#0A0A0B]">Dashboard</h1>
        <Button data-testid="run-eval-button" onClick={() => navigate("/runs")} className="bg-[#002FA7] text-white hover:bg-[#002482] rounded-sm">
          <Play size={16} weight="bold" className="mr-1.5" /> New Eval
        </Button>
      </div>

      {/* Metric cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard label="Faithfulness" value={avg.avg_faithfulness} threshold={config.faithfulness_min} />
        <MetricCard label="Answer Relevancy" value={avg.avg_relevancy} threshold={config.answer_relevancy_min} />
        <MetricCard label="Context Recall" value={avg.avg_recall} threshold={config.context_recall_min} />
        <MetricCard label="Context Precision" value={avg.avg_precision} threshold={config.context_precision_min} />
      </div>

      {/* Charts row */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <Card className="lg:col-span-8 bg-white border border-[#E4E4E7] rounded-sm shadow-none">
          <CardHeader className="p-4 pb-0">
            <CardTitle className="text-sm font-semibold tracking-wide uppercase text-[#52525B]">Recent Runs — Scores</CardTitle>
          </CardHeader>
          <CardContent className="p-4 pt-2">
            {barData.length > 0 ? (
              <ResponsiveContainer width="100%" height={280}>
                <BarChart data={barData} barGap={2}>
                  <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.1} />
                  <XAxis dataKey="name" tick={{ fontSize: 11, fontFamily: "IBM Plex Mono" }} />
                  <YAxis domain={[0, 1]} tick={{ fontSize: 11, fontFamily: "IBM Plex Mono" }} />
                  <Tooltip contentStyle={{ fontFamily: "IBM Plex Mono", fontSize: 12, borderRadius: 2 }} />
                  <Bar dataKey="faithfulness" name="Faithfulness" radius={[2, 2, 0, 0]}>
                    {barData.map((entry, i) => (
                      <Cell key={i} fill={entry.passed ? "#00875A" : "#DE350B"} />
                    ))}
                  </Bar>
                  <Bar dataKey="relevancy" name="Relevancy" fill="#002FA7" radius={[2, 2, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-[280px] flex items-center justify-center text-[#A1A1AA] font-mono text-sm">No completed runs yet</div>
            )}
          </CardContent>
        </Card>

        <Card className="lg:col-span-4 bg-white border border-[#E4E4E7] rounded-sm shadow-none">
          <CardHeader className="p-4 pb-0">
            <CardTitle className="text-sm font-semibold tracking-wide uppercase text-[#52525B]">Avg Metrics — Radar</CardTitle>
          </CardHeader>
          <CardContent className="p-4 pt-2 flex items-center justify-center">
            <ResponsiveContainer width="100%" height={280}>
              <RadarChart data={radarData}>
                <PolarGrid strokeOpacity={0.15} />
                <PolarAngleAxis dataKey="metric" tick={{ fontSize: 11, fontFamily: "IBM Plex Mono" }} />
                <PolarRadiusAxis domain={[0, 1]} tick={{ fontSize: 10, fontFamily: "IBM Plex Mono" }} />
                <Radar dataKey="value" stroke="#002FA7" fill="#002FA7" fillOpacity={0.15} strokeWidth={2} />
              </RadarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      {/* Summary counters */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {[
          { label: "Total Runs", value: stats.total_runs },
          { label: "Passed", value: stats.passed_runs },
          { label: "Failed", value: stats.failed_runs },
          { label: "Datasets", value: stats.total_datasets },
        ].map((s) => (
          <Card key={s.label} className="bg-white border border-[#E4E4E7] rounded-sm shadow-none">
            <CardContent className="p-4">
              <div className="text-xs font-mono uppercase tracking-[0.2em] text-[#A1A1AA] mb-1">{s.label}</div>
              <div className="metric-value text-3xl text-[#0A0A0B]">{s.value}</div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Recent runs table */}
      <Card className="bg-white border border-[#E4E4E7] rounded-sm shadow-none">
        <CardHeader className="p-4 pb-0">
          <CardTitle className="text-sm font-semibold tracking-wide uppercase text-[#52525B]">Recent Eval Runs</CardTitle>
        </CardHeader>
        <CardContent className="p-4 pt-2">
          <Table data-testid="eval-history-table">
            <TableHeader>
              <TableRow>
                <TableHead className="font-mono text-xs uppercase tracking-wider">Name</TableHead>
                <TableHead className="font-mono text-xs uppercase tracking-wider">Status</TableHead>
                <TableHead className="font-mono text-xs uppercase tracking-wider">Faith.</TableHead>
                <TableHead className="font-mono text-xs uppercase tracking-wider">Relev.</TableHead>
                <TableHead className="font-mono text-xs uppercase tracking-wider">Completed</TableHead>
                <TableHead></TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {(stats.recent_runs || []).map((run) => (
                <TableRow key={run.id} className="eval-row cursor-pointer" onClick={() => navigate(`/runs/${run.id}`)}>
                  <TableCell className="data-cell font-medium">{run.name || run.id?.substring(0, 8)}</TableCell>
                  <TableCell><StatusBadge status="completed" passed={run.passed} /></TableCell>
                  <TableCell className="data-cell">{run.metrics?.faithfulness?.toFixed(3) || "—"}</TableCell>
                  <TableCell className="data-cell">{run.metrics?.answer_relevancy?.toFixed(3) || "—"}</TableCell>
                  <TableCell className="data-cell text-[#A1A1AA]">{run.completed_at ? new Date(run.completed_at).toLocaleDateString() : "—"}</TableCell>
                  <TableCell><CaretRight size={16} className="text-[#A1A1AA]" /></TableCell>
                </TableRow>
              ))}
              {(!stats.recent_runs || stats.recent_runs.length === 0) && (
                <TableRow><TableCell colSpan={6} className="text-center text-[#A1A1AA] font-mono text-sm py-8">No eval runs yet</TableCell></TableRow>
              )}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  );
};

// ─── Eval Runs List ───
const EvalRunsList = () => {
  const [runs, setRuns] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showNewRun, setShowNewRun] = useState(false);
  const navigate = useNavigate();

  const fetchRuns = useCallback(async () => {
    try {
      const { data } = await axios.get(`${API}/eval-runs`);
      setRuns(data);
    } catch (e) { console.error(e); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { fetchRuns(); }, [fetchRuns]);

  const deleteRun = async (e, id) => {
    e.stopPropagation();
    try {
      await axios.delete(`${API}/eval-runs/${id}`);
      toast.success("Run deleted");
      fetchRuns();
    } catch (e) { toast.error("Failed to delete run"); }
  };

  return (
    <div data-testid="eval-runs-list" className="p-6 space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-4xl font-black tracking-tighter text-[#0A0A0B]">Eval Runs</h1>
        <Button data-testid="new-eval-run-button" onClick={() => setShowNewRun(true)} className="bg-[#002FA7] text-white hover:bg-[#002482] rounded-sm">
          <Play size={16} weight="bold" className="mr-1.5" /> New Evaluation
        </Button>
      </div>

      {showNewRun && <NewEvalRunForm onClose={() => setShowNewRun(false)} onCreated={() => { setShowNewRun(false); fetchRuns(); }} />}

      {loading ? (
        <div className="text-[#A1A1AA] font-mono text-sm">Loading...</div>
      ) : (
        <Card className="bg-white border border-[#E4E4E7] rounded-sm shadow-none">
          <CardContent className="p-0">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead className="font-mono text-xs uppercase tracking-wider pl-4">Name</TableHead>
                  <TableHead className="font-mono text-xs uppercase tracking-wider">Mode</TableHead>
                  <TableHead className="font-mono text-xs uppercase tracking-wider">Status</TableHead>
                  <TableHead className="font-mono text-xs uppercase tracking-wider">Faith.</TableHead>
                  <TableHead className="font-mono text-xs uppercase tracking-wider">Relev.</TableHead>
                  <TableHead className="font-mono text-xs uppercase tracking-wider">Recall</TableHead>
                  <TableHead className="font-mono text-xs uppercase tracking-wider">Prec.</TableHead>
                  <TableHead className="font-mono text-xs uppercase tracking-wider">Questions</TableHead>
                  <TableHead className="font-mono text-xs uppercase tracking-wider">Started</TableHead>
                  <TableHead></TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {runs.map((run) => (
                  <TableRow key={run.id} className="eval-row cursor-pointer" onClick={() => navigate(`/runs/${run.id}`)}>
                    <TableCell className="data-cell font-medium pl-4">{run.name || run.id?.substring(0, 8)}</TableCell>
                    <TableCell><Badge variant="outline" className="rounded-sm font-mono text-xs">{run.mode}</Badge></TableCell>
                    <TableCell><StatusBadge status={run.status} passed={run.passed} /></TableCell>
                    <TableCell className="data-cell">{run.metrics?.faithfulness?.toFixed(3) || "—"}</TableCell>
                    <TableCell className="data-cell">{run.metrics?.answer_relevancy?.toFixed(3) || "—"}</TableCell>
                    <TableCell className="data-cell">{run.metrics?.context_recall?.toFixed(3) || "—"}</TableCell>
                    <TableCell className="data-cell">{run.metrics?.context_precision?.toFixed(3) || "—"}</TableCell>
                    <TableCell className="data-cell">{run.total_questions || 0}</TableCell>
                    <TableCell className="data-cell text-[#A1A1AA]">{run.started_at ? new Date(run.started_at).toLocaleString() : "—"}</TableCell>
                    <TableCell>
                      <Button data-testid={`delete-run-${run.id}`} variant="ghost" size="sm" onClick={(e) => deleteRun(e, run.id)} className="text-[#A1A1AA] hover:text-[#DE350B]">
                        <Trash size={16} />
                      </Button>
                    </TableCell>
                  </TableRow>
                ))}
                {runs.length === 0 && (
                  <TableRow><TableCell colSpan={10} className="text-center text-[#A1A1AA] font-mono text-sm py-8">No eval runs. Start a new evaluation.</TableCell></TableRow>
                )}
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      )}
    </div>
  );
};

// ─── New Eval Run Form ───
const NewEvalRunForm = ({ onClose, onCreated }) => {
  const [mode, setMode] = useState("http");
  const [name, setName] = useState("");
  const [targetUrl, setTargetUrl] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [modulePath, setModulePath] = useState("");
  const [attrName, setAttrName] = useState("");
  const [datasetId, setDatasetId] = useState("");
  const [datasets, setDatasets] = useState([]);
  const [submitting, setSubmitting] = useState(false);
  const [config, setConfig] = useState({
    faithfulness_min: 0.85, answer_relevancy_min: 0.80,
    context_recall_min: 0.75, context_precision_min: 0.75,
    hallucination_rate_max: 0.15,
  });

  useEffect(() => {
    axios.get(`${API}/datasets`).then(({ data }) => setDatasets(data)).catch(() => {});
    axios.get(`${API}/config`).then(({ data }) => setConfig((prev) => ({ ...prev, ...data }))).catch(() => {});
  }, []);

  const handleSubmit = async () => {
    if (!datasetId) { toast.error("Select a dataset"); return; }
    if (mode === "http" && !targetUrl) { toast.error("Enter target URL"); return; }
    if (mode === "function" && (!modulePath || !attrName)) { toast.error("Enter module path and attribute"); return; }
    setSubmitting(true);
    try {
      await axios.post(`${API}/eval-runs`, {
        name, mode, target_url: targetUrl, api_key: apiKey,
        module_path: modulePath, attr_name: attrName,
        dataset_id: datasetId, config,
      });
      toast.success("Evaluation started");
      onCreated();
    } catch (e) {
      toast.error("Failed to start evaluation");
    } finally { setSubmitting(false); }
  };

  return (
    <Card data-testid="new-eval-form" className="bg-white border border-[#E4E4E7] rounded-sm shadow-none">
      <CardHeader className="p-4 pb-2 flex flex-row items-center justify-between">
        <CardTitle className="text-lg font-semibold tracking-tight">New Evaluation Run</CardTitle>
        <Button variant="ghost" size="sm" onClick={onClose} className="text-[#A1A1AA]">Close</Button>
      </CardHeader>
      <CardContent className="p-4 pt-0 space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <Label className="text-xs font-mono uppercase tracking-wider text-[#A1A1AA]">Run Name</Label>
            <Input data-testid="eval-name-input" value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g., v2.1 regression" className="rounded-sm border-[#E4E4E7] font-mono text-sm" />
          </div>
          <div>
            <Label className="text-xs font-mono uppercase tracking-wider text-[#A1A1AA]">Mode</Label>
            <Select data-testid="eval-mode-select" value={mode} onValueChange={setMode}>
              <SelectTrigger className="rounded-sm border-[#E4E4E7] font-mono text-sm"><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem value="http">HTTP Client</SelectItem>
                <SelectItem value="function">Function Call</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </div>

        {mode === "http" ? (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <Label className="text-xs font-mono uppercase tracking-wider text-[#A1A1AA]">Target URL</Label>
              <Input data-testid="eval-url-input" value={targetUrl} onChange={(e) => setTargetUrl(e.target.value)} placeholder="https://my-rag-service.com" className="rounded-sm border-[#E4E4E7] font-mono text-sm" />
            </div>
            <div>
              <Label className="text-xs font-mono uppercase tracking-wider text-[#A1A1AA]">API Key (optional)</Label>
              <Input data-testid="eval-apikey-input" type="password" value={apiKey} onChange={(e) => setApiKey(e.target.value)} placeholder="Bearer token" className="rounded-sm border-[#E4E4E7] font-mono text-sm" />
            </div>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <Label className="text-xs font-mono uppercase tracking-wider text-[#A1A1AA]">Module Path</Label>
              <Input data-testid="eval-module-input" value={modulePath} onChange={(e) => setModulePath(e.target.value)} placeholder="myapp.chain" className="rounded-sm border-[#E4E4E7] font-mono text-sm" />
            </div>
            <div>
              <Label className="text-xs font-mono uppercase tracking-wider text-[#A1A1AA]">Attribute</Label>
              <Input data-testid="eval-attr-input" value={attrName} onChange={(e) => setAttrName(e.target.value)} placeholder="rag_chain" className="rounded-sm border-[#E4E4E7] font-mono text-sm" />
            </div>
          </div>
        )}

        <div>
          <Label className="text-xs font-mono uppercase tracking-wider text-[#A1A1AA]">Dataset</Label>
          <Select data-testid="eval-dataset-select" value={datasetId} onValueChange={setDatasetId}>
            <SelectTrigger className="rounded-sm border-[#E4E4E7] font-mono text-sm"><SelectValue placeholder="Select a dataset" /></SelectTrigger>
            <SelectContent>
              {datasets.map((ds) => (
                <SelectItem key={ds.id} value={ds.id}>{ds.name} ({ds.count} items)</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <Separator />
        <div className="text-xs font-mono uppercase tracking-[0.2em] text-[#A1A1AA]">Threshold Config</div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {[
            { key: "faithfulness_min", label: "Faithfulness Min" },
            { key: "answer_relevancy_min", label: "Relevancy Min" },
            { key: "context_recall_min", label: "Recall Min" },
            { key: "context_precision_min", label: "Precision Min" },
          ].map(({ key, label }) => (
            <div key={key}>
              <div className="flex items-center justify-between mb-1">
                <Label className="text-xs text-[#52525B]">{label}</Label>
                <span className="font-mono text-sm text-[#0A0A0B]">{config[key]?.toFixed(2)}</span>
              </div>
              <Slider
                data-testid={`threshold-${key}`}
                value={[config[key] || 0]}
                onValueChange={(v) => setConfig((prev) => ({ ...prev, [key]: v[0] }))}
                min={0} max={1} step={0.01}
                className="w-full"
              />
            </div>
          ))}
        </div>

        <div className="flex gap-3 pt-2">
          <Button data-testid="submit-eval-button" onClick={handleSubmit} disabled={submitting} className="bg-[#002FA7] text-white hover:bg-[#002482] rounded-sm">
            {submitting ? "Starting..." : "Start Evaluation"}
          </Button>
          <Button variant="outline" onClick={onClose} className="rounded-sm border-[#E4E4E7]">Cancel</Button>
        </div>
      </CardContent>
    </Card>
  );
};

// ─── Eval Run Detail ───
const EvalRunDetail = () => {
  const { runId } = useParams();
  const [run, setRun] = useState(null);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  const fetchRun = useCallback(async () => {
    try {
      const { data } = await axios.get(`${API}/eval-runs/${runId}`);
      setRun(data);
    } catch (e) { console.error(e); }
    finally { setLoading(false); }
  }, [runId]);

  useEffect(() => {
    fetchRun();
    // Only poll when run is still in progress
    if (run?.status === "completed" || run?.status === "failed") return;
    const interval = setInterval(fetchRun, 5000);
    return () => clearInterval(interval);
  }, [fetchRun, run?.status]);

  if (loading) return <div className="p-8 text-[#A1A1AA] font-mono text-sm">Loading...</div>;
  if (!run) return <div className="p-8 text-[#DE350B] font-mono text-sm">Run not found</div>;

  const metrics = run.metrics || {};
  const config = run.config || {};

  const radarData = [
    { metric: "Faith.", value: metrics.faithfulness || 0 },
    { metric: "Relev.", value: metrics.answer_relevancy || 0 },
    { metric: "Recall", value: metrics.context_recall || 0 },
    { metric: "Prec.", value: metrics.context_precision || 0 },
  ];

  return (
    <div data-testid="eval-detail-view" className="p-6 space-y-6">
      <div className="flex items-center gap-3">
        <Button variant="ghost" size="sm" onClick={() => navigate("/runs")} className="text-[#52525B]">
          <ArrowLeft size={18} className="mr-1" /> Back
        </Button>
      </div>

      <div className="flex items-center gap-4">
        <h1 className="text-4xl font-black tracking-tighter text-[#0A0A0B]">{run.name || run.id?.substring(0, 8)}</h1>
        <StatusBadge status={run.status} passed={run.passed} />
      </div>

      <div className="flex flex-wrap gap-4 text-sm font-mono text-[#52525B]">
        <span>ID: {run.id?.substring(0, 12)}...</span>
        <span>Mode: {run.mode}</span>
        <span>Questions: {run.total_questions}</span>
        {run.started_at && <span>Started: {new Date(run.started_at).toLocaleString()}</span>}
      </div>

      {run.status === "running" && (
        <Card className="bg-[#FFFAE6] border border-[#FF991F] rounded-sm shadow-none">
          <CardContent className="p-4">
            <div className="flex items-center gap-2 mb-2">
              <Clock size={18} className="text-[#FF991F]" />
              <span className="font-mono text-sm text-[#FF991F]">Evaluation in progress...</span>
            </div>
            <Progress value={33} className="h-1.5 progress-animate" />
          </CardContent>
        </Card>
      )}

      {run.error && (
        <Card className="bg-[#FFEBE6] border border-[#DE350B] rounded-sm shadow-none">
          <CardContent className="p-4">
            <div className="font-mono text-sm text-[#DE350B]">Error: {run.error}</div>
          </CardContent>
        </Card>
      )}

      {run.status === "completed" && (
        <>
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
            {/* Left: Scores + Config */}
            <div className="lg:col-span-4 space-y-4">
              <Card className="bg-white border border-[#E4E4E7] rounded-sm shadow-none">
                <CardHeader className="p-4 pb-2">
                  <CardTitle className="text-sm font-semibold tracking-wide uppercase text-[#52525B]">Score Breakdown</CardTitle>
                </CardHeader>
                <CardContent className="p-4 pt-0 space-y-3">
                  {[
                    { label: "Faithfulness", val: metrics.faithfulness, th: config.faithfulness_min },
                    { label: "Answer Relevancy", val: metrics.answer_relevancy, th: config.answer_relevancy_min },
                    { label: "Context Recall", val: metrics.context_recall, th: config.context_recall_min },
                    { label: "Context Precision", val: metrics.context_precision, th: config.context_precision_min },
                    { label: "Hallucination Rate", val: metrics.hallucination_rate, th: config.hallucination_rate_max, inverted: true },
                  ].map(({ label, val, th, inverted }) => {
                    const passed = inverted ? (th ? val <= th : true) : (th ? val >= th : true);
                    return (
                      <div key={label} className="flex items-center justify-between">
                        <span className="text-sm text-[#52525B]">{label}</span>
                        <div className="flex items-center gap-2">
                          <span className="font-mono text-sm text-[#0A0A0B]">{val?.toFixed(4) || "—"}</span>
                          {th !== undefined && (
                            <Badge variant="outline" className={`text-xs rounded-sm ${passed ? "text-[#00875A] border-[#00875A]" : "text-[#DE350B] border-[#DE350B]"}`}>
                              {passed ? "PASS" : "FAIL"}
                            </Badge>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </CardContent>
              </Card>

              <Card className="bg-white border border-[#E4E4E7] rounded-sm shadow-none">
                <CardHeader className="p-4 pb-2">
                  <CardTitle className="text-sm font-semibold tracking-wide uppercase text-[#52525B]">Radar</CardTitle>
                </CardHeader>
                <CardContent className="p-4 pt-0">
                  <ResponsiveContainer width="100%" height={220}>
                    <RadarChart data={radarData}>
                      <PolarGrid strokeOpacity={0.15} />
                      <PolarAngleAxis dataKey="metric" tick={{ fontSize: 11, fontFamily: "IBM Plex Mono" }} />
                      <PolarRadiusAxis domain={[0, 1]} tick={{ fontSize: 10, fontFamily: "IBM Plex Mono" }} />
                      <Radar dataKey="value" stroke="#002FA7" fill="#002FA7" fillOpacity={0.15} strokeWidth={2} />
                    </RadarChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>

              {run.failures && run.failures.length > 0 && (
                <Card className="bg-[#FFEBE6] border border-[#DE350B] rounded-sm shadow-none">
                  <CardContent className="p-4">
                    <div className="text-xs font-mono uppercase tracking-[0.2em] text-[#DE350B] mb-2">Threshold Failures</div>
                    {run.failures.map((f, i) => (
                      <div key={i} className="font-mono text-xs text-[#DE350B]">{f}</div>
                    ))}
                  </CardContent>
                </Card>
              )}
            </div>

            {/* Right: Per-question breakdown */}
            <div className="lg:col-span-8">
              <Card className="bg-white border border-[#E4E4E7] rounded-sm shadow-none">
                <CardHeader className="p-4 pb-2">
                  <CardTitle className="text-sm font-semibold tracking-wide uppercase text-[#52525B]">
                    Per-Question Breakdown ({run.details?.length || 0} questions)
                  </CardTitle>
                </CardHeader>
                <CardContent className="p-4 pt-0">
                  <ScrollArea className="h-[600px]">
                    <Accordion type="multiple" className="w-full">
                      {(run.details || []).map((detail, idx) => (
                        <AccordionItem key={idx} value={`q-${idx}`}>
                          <AccordionTrigger className="text-left hover:no-underline py-3">
                            <div className="flex items-center gap-2 flex-1 pr-4">
                              <span className="font-mono text-xs text-[#A1A1AA] w-8">Q{idx + 1}</span>
                              <span className="text-sm text-[#0A0A0B] flex-1 truncate">{detail.question}</span>
                              <div className="flex gap-1">
                                {[
                                  { key: "faithfulness", val: detail.faithfulness },
                                  { key: "answer_relevancy", val: detail.answer_relevancy },
                                ].map(({ key, val }) => (
                                  <Badge key={key} variant="outline" className={`text-xs rounded-sm font-mono ${val >= 0.75 ? "text-[#00875A] border-[#00875A]" : "text-[#DE350B] border-[#DE350B]"}`}>
                                    {val?.toFixed(2)}
                                  </Badge>
                                ))}
                              </div>
                            </div>
                          </AccordionTrigger>
                          <AccordionContent>
                            <div className="space-y-3 pl-8 pb-2">
                              <div>
                                <div className="text-xs font-mono uppercase tracking-wider text-[#A1A1AA] mb-1">Ground Truth</div>
                                <div className="text-sm text-[#52525B] bg-[#F0F0F4] p-2 rounded-sm">{detail.ground_truth}</div>
                              </div>
                              <div>
                                <div className="text-xs font-mono uppercase tracking-wider text-[#A1A1AA] mb-1">Generated Answer</div>
                                <div className="text-sm text-[#0A0A0B] bg-[#F7F7F9] p-2 rounded-sm border border-[#E4E4E7]">{detail.answer}</div>
                              </div>
                              <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
                                {[
                                  { label: "Faith.", val: detail.faithfulness },
                                  { label: "Relev.", val: detail.answer_relevancy },
                                  { label: "Recall", val: detail.context_recall },
                                  { label: "Prec.", val: detail.context_precision },
                                ].map(({ label, val }) => (
                                  <div key={label} className="bg-[#F0F0F4] p-2 rounded-sm text-center">
                                    <div className="text-xs font-mono text-[#A1A1AA]">{label}</div>
                                    <div className={`font-mono text-lg ${val >= 0.75 ? "text-[#00875A]" : "text-[#DE350B]"}`}>{val?.toFixed(3)}</div>
                                  </div>
                                ))}
                              </div>
                              {detail.contexts && detail.contexts.length > 0 && (
                                <div>
                                  <div className="text-xs font-mono uppercase tracking-wider text-[#A1A1AA] mb-1">Retrieved Contexts</div>
                                  {detail.contexts.map((ctx, ci) => (
                                    <div key={ci} className="text-xs font-mono text-[#52525B] bg-white p-2 rounded-sm border border-[#E4E4E7] mb-1">{ctx}</div>
                                  ))}
                                </div>
                              )}
                            </div>
                          </AccordionContent>
                        </AccordionItem>
                      ))}
                    </Accordion>
                  </ScrollArea>
                </CardContent>
              </Card>
            </div>
          </div>
        </>
      )}
    </div>
  );
};

// ─── Datasets Page ───
const DatasetsPage = () => {
  const [datasets, setDatasets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showUpload, setShowUpload] = useState(false);
  const [newName, setNewName] = useState("");
  const [newJson, setNewJson] = useState("");

  const fetchDatasets = useCallback(async () => {
    try {
      const { data } = await axios.get(`${API}/datasets`);
      setDatasets(data);
    } catch (e) { console.error(e); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { fetchDatasets(); }, [fetchDatasets]);

  const handleUpload = async () => {
    if (!newName.trim()) { toast.error("Enter a dataset name"); return; }
    try {
      const items = JSON.parse(newJson);
      if (!Array.isArray(items)) { toast.error("JSON must be an array"); return; }
      await axios.post(`${API}/datasets`, { name: newName, items });
      toast.success("Dataset created");
      setShowUpload(false);
      setNewName("");
      setNewJson("");
      fetchDatasets();
    } catch (e) {
      toast.error("Invalid JSON or upload failed");
    }
  };

  const deleteDataset = async (id) => {
    try {
      await axios.delete(`${API}/datasets/${id}`);
      toast.success("Dataset deleted");
      fetchDatasets();
    } catch (e) { toast.error("Failed to delete"); }
  };

  return (
    <div data-testid="datasets-page" className="p-6 space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-4xl font-black tracking-tighter text-[#0A0A0B]">Datasets</h1>
        <Button data-testid="dataset-upload-button" onClick={() => setShowUpload(!showUpload)} className="bg-[#002FA7] text-white hover:bg-[#002482] rounded-sm">
          <Database size={16} weight="bold" className="mr-1.5" /> Upload Dataset
        </Button>
      </div>

      {showUpload && (
        <Card className="bg-white border border-[#E4E4E7] rounded-sm shadow-none">
          <CardContent className="p-4 space-y-4">
            <div>
              <Label className="text-xs font-mono uppercase tracking-wider text-[#A1A1AA]">Dataset Name</Label>
              <Input data-testid="dataset-name-input" value={newName} onChange={(e) => setNewName(e.target.value)} placeholder="e.g., Production QA v3" className="rounded-sm border-[#E4E4E7] font-mono text-sm" />
            </div>
            <div>
              <Label className="text-xs font-mono uppercase tracking-wider text-[#A1A1AA]">JSON Data</Label>
              <Textarea data-testid="dataset-json-input" value={newJson} onChange={(e) => setNewJson(e.target.value)} placeholder='[{"question": "...", "ground_truth": "...", "relevant_contexts": [...]}]' rows={8} className="rounded-sm border-[#E4E4E7] font-mono text-xs" />
            </div>
            <div className="flex gap-3">
              <Button data-testid="dataset-submit-button" onClick={handleUpload} className="bg-[#002FA7] text-white hover:bg-[#002482] rounded-sm">Save Dataset</Button>
              <Button variant="outline" onClick={() => setShowUpload(false)} className="rounded-sm border-[#E4E4E7]">Cancel</Button>
            </div>
          </CardContent>
        </Card>
      )}

      {loading ? (
        <div className="text-[#A1A1AA] font-mono text-sm">Loading...</div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {datasets.map((ds) => (
            <Card key={ds.id} className="bg-white border border-[#E4E4E7] rounded-sm shadow-none card-lift">
              <CardContent className="p-4">
                <div className="flex items-center justify-between mb-2">
                  <h3 className="text-sm font-semibold text-[#0A0A0B] truncate flex-1">{ds.name}</h3>
                  <Button variant="ghost" size="sm" onClick={() => deleteDataset(ds.id)} className="text-[#A1A1AA] hover:text-[#DE350B] ml-2">
                    <Trash size={14} />
                  </Button>
                </div>
                <div className="flex items-center gap-3 text-xs font-mono text-[#A1A1AA]">
                  <span>{ds.count} items</span>
                  <span>{ds.created_at ? new Date(ds.created_at).toLocaleDateString() : "—"}</span>
                </div>
              </CardContent>
            </Card>
          ))}
          {datasets.length === 0 && (
            <div className="col-span-full text-center text-[#A1A1AA] font-mono text-sm py-8">No datasets. Upload one to get started.</div>
          )}
        </div>
      )}
    </div>
  );
};

// ─── Config Page ───
const ConfigPage = () => {
  const [config, setConfig] = useState({
    faithfulness_min: 0.85, answer_relevancy_min: 0.80,
    context_recall_min: 0.75, context_precision_min: 0.75,
    hallucination_rate_max: 0.15,
  });
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    axios.get(`${API}/config`).then(({ data }) => setConfig((prev) => ({ ...prev, ...data }))).catch(() => {});
  }, []);

  const handleSave = async () => {
    setSaving(true);
    try {
      await axios.put(`${API}/config`, config);
      toast.success("Thresholds saved");
    } catch (e) { toast.error("Failed to save"); }
    finally { setSaving(false); }
  };

  return (
    <div data-testid="config-page" className="p-6 space-y-6">
      <h1 className="text-4xl font-black tracking-tighter text-[#0A0A0B]">Threshold Configuration</h1>
      <p className="text-sm text-[#52525B]">Set minimum thresholds for RAGAS metrics. Eval runs will be marked as FAIL if any metric falls below its threshold.</p>

      <Card className="bg-white border border-[#E4E4E7] rounded-sm shadow-none max-w-2xl">
        <CardContent className="p-6 space-y-6">
          {[
            { key: "faithfulness_min", label: "Faithfulness Minimum", desc: "Factual consistency with retrieved context" },
            { key: "answer_relevancy_min", label: "Answer Relevancy Minimum", desc: "How relevant the answer is to the question" },
            { key: "context_recall_min", label: "Context Recall Minimum", desc: "Coverage of ground truth by retrieved contexts" },
            { key: "context_precision_min", label: "Context Precision Minimum", desc: "Proportion of relevant retrieved contexts" },
            { key: "hallucination_rate_max", label: "Hallucination Rate Maximum", desc: "Maximum allowed hallucination rate (1 - faithfulness)" },
          ].map(({ key, label, desc }) => (
            <div key={key}>
              <div className="flex items-center justify-between mb-1">
                <div>
                  <Label className="text-sm font-semibold text-[#0A0A0B]">{label}</Label>
                  <p className="text-xs text-[#A1A1AA]">{desc}</p>
                </div>
                <span data-testid={`threshold-value-${key}`} className="font-mono text-lg text-[#002FA7] font-semibold">{config[key]?.toFixed(2)}</span>
              </div>
              <Slider
                data-testid={`threshold-config-slider-${key}`}
                value={[config[key] || 0]}
                onValueChange={(v) => setConfig((prev) => ({ ...prev, [key]: v[0] }))}
                min={0} max={1} step={0.01}
                className="w-full"
              />
            </div>
          ))}

          <Separator />
          <Button data-testid="save-config-button" onClick={handleSave} disabled={saving} className="bg-[#002FA7] text-white hover:bg-[#002482] rounded-sm">
            {saving ? "Saving..." : "Save Thresholds"}
          </Button>
        </CardContent>
      </Card>
    </div>
  );
};

// ─── Demo RAG Page ───
const DemoPage = () => {
  const [status, setStatus] = useState(null);
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState(null);
  const [querying, setQuerying] = useState(false);
  const [datasets, setDatasets] = useState([]);
  const [demoDatasetId, setDemoDatasetId] = useState("");
  const [runningEval, setRunningEval] = useState(false);
  const [evalRunId, setEvalRunId] = useState(null);
  const navigate = useNavigate();

  useEffect(() => {
    axios.get(`${API}/demo/status`).then(({ data }) => setStatus(data)).catch(() => {});
    axios.get(`${API}/datasets`).then(({ data }) => {
      setDatasets(data);
      const demoDs = data.find((d) => d.name.includes("Demo RAG Pipeline"));
      if (demoDs) setDemoDatasetId(demoDs.id);
    }).catch(() => {});
  }, []);

  const seedDemoDataset = async () => {
    try {
      const { data } = await axios.post(`${API}/demo/seed-dataset`);
      toast.success(data.message);
      setDemoDatasetId(data.dataset_id);
      const updated = await axios.get(`${API}/datasets`);
      setDatasets(updated.data);
    } catch (e) { toast.error("Failed to seed demo dataset"); }
  };

  const handleQuery = async () => {
    if (!question.trim()) return;
    setQuerying(true);
    setResult(null);
    try {
      const { data } = await axios.post(`${API}/demo/query`, { question });
      setResult(data);
    } catch (e) {
      toast.error("Query failed — is OPENAI_API_KEY set?");
    } finally { setQuerying(false); }
  };

  const runDemoEval = async () => {
    if (!demoDatasetId) {
      toast.error("Seed the demo dataset first");
      return;
    }
    setRunningEval(true);
    try {
      const backendUrl = process.env.REACT_APP_BACKEND_URL;
      const { data } = await axios.post(`${API}/eval-runs`, {
        name: `Demo Eval — ${new Date().toLocaleString()}`,
        mode: "http",
        target_url: `${backendUrl}/api/demo`,
        api_key: "",
        dataset_id: demoDatasetId,
        config: {
          faithfulness_min: 0.85, answer_relevancy_min: 0.80,
          context_recall_min: 0.75, context_precision_min: 0.75,
          hallucination_rate_max: 0.15,
        },
      });
      setEvalRunId(data.id);
      toast.success("Demo evaluation started — redirecting to run detail...");
      setTimeout(() => navigate(`/runs/${data.id}`), 1500);
    } catch (e) {
      toast.error("Failed to start evaluation");
    } finally { setRunningEval(false); }
  };

  return (
    <div data-testid="demo-page" className="p-6 space-y-6">
      <h1 className="text-4xl font-black tracking-tighter text-[#0A0A0B]">Demo RAG Pipeline</h1>
      <p className="text-sm text-[#52525B] max-w-2xl">
        A self-contained RAG pipeline with 8 knowledge-base documents (Python, FastAPI, ML, RAG, Vector DBs, LangChain, RAGAS, Prompt Engineering), backed by ChromaDB + GPT-4o. Use it to test-drive the eval pipeline.
      </p>

      {/* Status Card */}
      <Card className="bg-white border border-[#E4E4E7] rounded-sm shadow-none max-w-2xl">
        <CardHeader className="p-4 pb-2">
          <CardTitle className="text-sm font-semibold tracking-wide uppercase text-[#52525B]">Pipeline Status</CardTitle>
        </CardHeader>
        <CardContent className="p-4 pt-0">
          {status ? (
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm">
              <div>
                <div className="text-xs font-mono uppercase tracking-wider text-[#A1A1AA]">Status</div>
                <Badge className={`mt-1 rounded-sm border-0 font-mono text-xs ${status.available ? "bg-[#E3FCEF] text-[#00875A]" : "bg-[#FFEBE6] text-[#DE350B]"}`}>
                  {status.available ? "READY" : "UNAVAILABLE"}
                </Badge>
              </div>
              <div>
                <div className="text-xs font-mono uppercase tracking-wider text-[#A1A1AA]">Mode</div>
                <div className="font-mono text-xs text-[#0A0A0B] mt-1">{status.mode}</div>
              </div>
              <div>
                <div className="text-xs font-mono uppercase tracking-wider text-[#A1A1AA]">Documents</div>
                <div className="font-mono text-lg text-[#0A0A0B] mt-1">{status.documents}</div>
              </div>
              <div>
                <div className="text-xs font-mono uppercase tracking-wider text-[#A1A1AA]">Model</div>
                <div className="font-mono text-sm text-[#0A0A0B] mt-1">{status.model}</div>
              </div>
              <div>
                <div className="text-xs font-mono uppercase tracking-wider text-[#A1A1AA]">Vector Store</div>
                <div className="font-mono text-sm text-[#0A0A0B] mt-1">{status.vector_store}</div>
              </div>
            </div>
          ) : (
            <div className="text-[#A1A1AA] font-mono text-sm">Checking status...</div>
          )}
        </CardContent>
      </Card>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 max-w-5xl">
        {/* Try a Query */}
        <Card className="bg-white border border-[#E4E4E7] rounded-sm shadow-none">
          <CardHeader className="p-4 pb-2">
            <CardTitle className="text-sm font-semibold tracking-wide uppercase text-[#52525B]">Try a Query</CardTitle>
          </CardHeader>
          <CardContent className="p-4 pt-0 space-y-3">
            <Input
              data-testid="demo-query-input"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleQuery()}
              placeholder="e.g., What is RAG and how does it work?"
              className="rounded-sm border-[#E4E4E7] font-mono text-sm"
            />
            <Button
              data-testid="demo-query-button"
              onClick={handleQuery}
              disabled={querying || !question.trim()}
              className="bg-[#002FA7] text-white hover:bg-[#002482] rounded-sm w-full"
            >
              {querying ? "Querying..." : "Ask Demo Pipeline"}
            </Button>

            {result && (
              <div className="space-y-2 mt-3">
                <div>
                  <div className="text-xs font-mono uppercase tracking-wider text-[#A1A1AA] mb-1">Answer</div>
                  <div className="text-sm text-[#0A0A0B] bg-[#F7F7F9] p-3 rounded-sm border border-[#E4E4E7]">{result.answer}</div>
                </div>
                {result.contexts && result.contexts.length > 0 && (
                  <div>
                    <div className="text-xs font-mono uppercase tracking-wider text-[#A1A1AA] mb-1">Retrieved Contexts ({result.contexts.length})</div>
                    {result.contexts.map((ctx, i) => (
                      <div key={i} className="text-xs font-mono text-[#52525B] bg-white p-2 rounded-sm border border-[#E4E4E7] mb-1 leading-relaxed">{ctx}</div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Run Full Evaluation */}
        <Card className="bg-white border border-[#E4E4E7] rounded-sm shadow-none">
          <CardHeader className="p-4 pb-2">
            <CardTitle className="text-sm font-semibold tracking-wide uppercase text-[#52525B]">Run Full Evaluation</CardTitle>
          </CardHeader>
          <CardContent className="p-4 pt-0 space-y-4">
            <p className="text-sm text-[#52525B]">
              Run the complete rag_eval pipeline against this demo service. It will query all 8 questions, score them with LLM-as-judge, and generate a full eval report.
            </p>

            <div className="bg-[#F0F0F4] p-3 rounded-sm">
              <div className="text-xs font-mono uppercase tracking-wider text-[#A1A1AA] mb-2">Evaluation Setup</div>
              <div className="space-y-1 text-xs font-mono text-[#52525B]">
                <div>Mode: <span className="text-[#0A0A0B]">HTTP Client</span></div>
                <div>Target: <span className="text-[#0A0A0B]">/api/demo/query</span></div>
                <div>Dataset: <span className="text-[#0A0A0B]">{demoDatasetId ? "Demo RAG Pipeline (8 docs)" : "Not seeded yet"}</span></div>
                <div>Metrics: <span className="text-[#0A0A0B]">Faithfulness, Relevancy, Recall, Precision</span></div>
              </div>
            </div>

            {!demoDatasetId && (
              <Button
                data-testid="seed-demo-dataset-button"
                onClick={seedDemoDataset}
                variant="outline"
                className="rounded-sm border-[#E4E4E7] w-full"
              >
                <Database size={16} className="mr-1.5" /> Seed Demo Dataset First
              </Button>
            )}

            <Button
              data-testid="run-demo-eval-button"
              onClick={runDemoEval}
              disabled={runningEval || !demoDatasetId}
              className="bg-[#002FA7] text-white hover:bg-[#002482] rounded-sm w-full"
            >
              {runningEval ? "Starting evaluation..." : "Run Demo Evaluation"}
            </Button>

            {evalRunId && (
              <div className="bg-[#E3FCEF] p-3 rounded-sm">
                <div className="text-xs font-mono text-[#00875A]">
                  Evaluation started. Redirecting to results...
                </div>
              </div>
            )}

            <Separator />
            <div className="text-xs font-mono uppercase tracking-wider text-[#A1A1AA]">CLI Equivalent</div>
            <div className="bg-[#0A0A0B] text-[#E4E4E7] p-3 rounded-sm font-mono text-xs overflow-x-auto">
              <code>
                python -m rag_eval \<br />
                &nbsp;&nbsp;--mode http \<br />
                &nbsp;&nbsp;--url {process.env.REACT_APP_BACKEND_URL}/api/demo \<br />
                &nbsp;&nbsp;--dataset ./tests/fixtures/dataset.json \<br />
                &nbsp;&nbsp;--config ./eval_config.yaml
              </code>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

// ─── App Layout ───
const AppLayout = ({ children }) => (
  <div className="flex min-h-screen">
    <Sidebar />
    <main className="flex-1 min-h-screen overflow-auto">{children}</main>
  </div>
);

// ─── App ───
function App() {
  return (
    <TooltipProvider>
      <BrowserRouter>
        <Toaster position="top-right" richColors />
        <AppLayout>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/demo" element={<DemoPage />} />
            <Route path="/runs" element={<EvalRunsList />} />
            <Route path="/runs/:runId" element={<EvalRunDetail />} />
            <Route path="/datasets" element={<DatasetsPage />} />
            <Route path="/config" element={<ConfigPage />} />
          </Routes>
        </AppLayout>
      </BrowserRouter>
    </TooltipProvider>
  );
}

export default App;
