import React, { useState } from "react";
import { apiGenerate, apiRun, apiAgent, apiHealth } from "./services/api";

const ALL_SCENARIOS = ["happy_path","auth_negative","schema_contract","boundary","error_codes"];

export default function App(){
  const [file, setFile] = useState(null);
  const [baseUrl, setBaseUrl] = useState("https://jsonplaceholder.typicode.com");
  const [timeout, setTimeoutMs] = useState(20);
  const [outDir, setOutDir] = useState("tests_generated/");
  const [negMode, setNegMode] = useState("auto");
  const [scenarios, setScenarios] = useState(ALL_SCENARIOS.slice());
  const [iterations, setIterations] = useState(2);
  const [status, setStatus] = useState("");

  const toggleScenario = (s)=> setScenarios(prev=> prev.includes(s)? prev.filter(x=>x!==s): [...prev,s]);

  const doGenerate = async()=>{
    if(!file){ setStatus("Upload spec first"); return; }
    setStatus("Generating...");
    try{
      const res = await apiGenerate(file, baseUrl, timeout, outDir, negMode, scenarios);
      setStatus(`Generated ${res.generated} module(s).`);
    }catch(e){ setStatus("Generate failed: " + (e?.message||"Unknown")); }
  };

  const doRun = async()=>{
    setStatus("Running...");
    try{
      const res = await apiRun(outDir, "reports");
      setStatus(res.ok? `Passed. See reports/report.html` : `Failed. See reports/report.html`);
    }catch(e){ setStatus("Run failed: " + (e?.message||"Unknown")); }
  };

  const doAgent = async()=>{
    if(!file){ setStatus("Upload spec first"); return; }
    setStatus("Agent running...");
    try{
      await apiAgent(file, baseUrl, timeout, outDir, iterations, negMode);
      setStatus("Agent done. Check reports/report.html");
    }catch(e){ setStatus("Agent failed: " + (e?.message||"Unknown")); }
  };

  const chk = async()=>{
    try{ const h = await apiHealth(); setStatus(`Server: ${h.status}`);}catch{ setStatus("Server not reachable");}
  }

  return (
    <div style={{maxWidth:900, margin:"40px auto", fontFamily:"Inter, system-ui, Arial"}}>
      <h1>AegisAPI – Agentic Test Automation</h1>
      <input type="file" accept=".yaml,.yml,.json" onChange={e=>setFile(e.target.files?.[0]||null)}/>
      <div style={{display:"grid", gap:8, marginTop:12}}>
        <label>Base URL</label><input value={baseUrl} onChange={e=>setBaseUrl(e.target.value)}/>
        <label>Timeout (sec)</label><input type="number" value={timeout} onChange={e=>setTimeoutMs(Number(e.target.value))}/>
        <label>Output Dir</label><input value={outDir} onChange={e=>setOutDir(e.target.value)}/>
        <label>Negative Mode</label>
        <select value={negMode} onChange={e=>setNegMode(e.target.value)}>
          <option value="auto">auto (skip on 2xx)</option>
          <option value="strict">strict (fail on 2xx)</option>
        </select>
        <label>Iterations (Agent)</label><input type="number" value={iterations} onChange={e=>setIterations(Number(e.target.value)||1)}/>
        <div>
          <label>Scenarios</label>
          <div style={{display:"flex", flexWrap:"wrap", gap:12, marginTop:6}}>
            {ALL_SCENARIOS.map(s=> (
              <label key={s} style={{display:"flex", alignItems:"center", gap:6}}>
                <input type="checkbox" checked={scenarios.includes(s)} onChange={()=>toggleScenario(s)}/>{s}
              </label>
            ))}
          </div>
        </div>
      </div>
      <div style={{display:"flex", gap:8, marginTop:12}}>
        <button onClick={chk}>Check Server</button>
        <button onClick={doGenerate} disabled={!file}>Generate Tests</button>
        <button onClick={doRun}>Run</button>
        <button onClick={doAgent} disabled={!file}>Agent Run</button>
      </div>
      {status && <div style={{marginTop:12, color:"#555"}}>{status}</div>}

{selection.length > 0 && (
    <div style={{marginTop:16}}>
      <h3>Selection Preview</h3>
      <table border="1" cellPadding="6" style={{borderCollapse:"collapse", width:"100%"}}>
        <thead><tr><th>Method</th><th>Path</th><th>neg_proba</th><th>Decision</th><th>Scenarios</th></tr></thead>
        <tbody>
          {selection.map((s,i)=>(
            <tr key={i}>
              <td>{s.method}</td>
              <td>{s.path}</td>
              <td>{s.neg_proba.toFixed(2)}</td>
              <td>{s.decision}</td>
              <td>{(s.scenarios||[]).join(", ")}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )}
    </div>
  );
}
