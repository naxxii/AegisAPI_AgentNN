import axios from "axios";
const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";
export async function apiGenerate(file, baseUrl, timeout, outDir, negMode, scenarios) {
  const form = new FormData();
  form.append("spec", file);
  form.append("base_url", baseUrl);
  form.append("timeout", String(timeout));
  form.append("out_dir", outDir);
  form.append("neg_mode", negMode);
  form.append("scenarios", (scenarios||[]).join(","));
  const res = await axios.post(`${API_BASE}/api/generate`, form);
  return res.data;
}
export async function apiRun(testsDir, reportDir) {
  const form = new FormData();
  form.append("tests_dir", testsDir);
  form.append("report_dir", reportDir);
  const res = await axios.post(`${API_BASE}/api/run`, form);
  return res.data;
}
export async function apiAgent(file, baseUrl, timeout, outDir, iterations, negMode) {
  const form = new FormData();
  form.append("spec", file);
  form.append("base_url", baseUrl);
  form.append("timeout", String(timeout));
  form.append("out_dir", outDir);
  form.append("iterations", String(iterations));
  form.append("neg_mode", negMode);
  const res = await axios.post(`${API_BASE}/api/agent`, form);
  return res.data;
}
export async function apiHealth(){ const r = await axios.get(`${API_BASE}/api/health`); return r.data; }
