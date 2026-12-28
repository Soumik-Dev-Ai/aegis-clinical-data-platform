/**
 * Live adapter. Workspace-qualified Django API.
 * Private responses are returned to the caller and never cached or persisted here.
 */
import { ApiError } from "./errors";
import type {
  ExecutionResponse,
  PartAuthorization,
  ServiceAdapter,
  Session,
} from "./types";

import {hashBlob} from "./upload";
import type {Membership, Criteria, ExecutionRequest, DatasetSummary, DatasetState, RunDetail, RunSummary, FileRole} from "./types";

const filename = (role: FileRole) => role==="archive"?"archive.zip":role+".csv";
function uploadSession(r:any){
  return {id:r.id,datasetId:r.dataset_id,expiresAt:r.expires_at,partBytes:r.part_bytes,
    receipts:(r.receipts??[]).map((p:any)=>{if(!/^[0-9a-f]{64}$/.test(p.digest))throw new ApiError(503,"invalid_receipt");return {role:p.role.split(".")[0],part:p.number,digest:p.digest}})};
}
function datasetState(status:string):DatasetState {
  const states:Record<string,DatasetState>={published:"active",staging:"processing",uploading:"uploading",queued:"quarantined",
    inspecting:"scanning",processing:"processing",inspection_pending:"quarantined",candidate:"review",baseline:"review",
    review_required:"review",cancelled:"cancelled"};
  return states[status]??"failed";
}
function dataset(d:any):DatasetSummary{
  return {id:d.id,name:d.name,updatedAt:d.updated_at??d.created_at,state:d.archived?"archived":d.active_snapshot_id?"active":datasetState(d.latest_status)};
}
function run(r:any):RunSummary{
  const statuses:Record<string,RunSummary["status"]>={candidate:"succeeded",baseline:"succeeded",completed:"succeeded",running:"running",
    processing:"running",inspecting:"running",uploading:"running",queued:"queued",cancelled:"cancelled",
    review_required:"blocked",inspection_pending:"blocked",blocked:"blocked",evidence_unavailable:"blocked"};
  return {id:r.id,type:r.type==="import"?"import":"research",datasetId:r.dataset_id??r.snapshot__dataset_id,
    datasetName:r.dataset_name??r.dataset__name??r.snapshot__dataset__name,status:statuses[r.status]??"failed",
    startedAt:r.created_at,endedAt:r.completed_at??undefined};
}
const operators={gt:">",gte:">=",lt:"<",lte:"<="};
function definition(c:Criteria){
  if(!c.diagnosis||!c.medication||!c.lab) throw new ApiError(422,"incomplete_definition");
  const med=c.medication;
  return {population:"distinct_patients",diagnosis:{system:"SNOMED_CT",code:c.diagnosis.code,timing:"any"},
    exposure:med.system==="Ingredient"?{ingredient:med.code,occurrence:"first_recorded"}:
      {system:"RXNORM",code:med.code,occurrence:"first_recorded"},
    age:{at:"exposure",min_years:Number(c.minAge)},
    observation:{system:"LOINC",code:c.lab.code,unit:c.lab.unit,operator:operators[c.operator],value:c.threshold,
      relative_to:"exposure",min_days:c.labTiming==="later_calendar_day"?1:0,max_days:null,min_events:1}};
}
function fromDefinition(d:any):Criteria{
  const op=(Object.keys(operators) as Criteria["operator"][]).find(k=>operators[k]===d.observation?.operator);
  if(!op||!d.diagnosis||!d.age||!d.exposure||![0,1].includes(d.observation.min_days)||d.observation.max_days!==null)
    throw new ApiError(422,"unsupported_editor_definition");
  const med=d.exposure.ingredient??d.exposure.code;
  return {diagnosis:{code:d.diagnosis.code,label:d.diagnosis.code,system:"SNOMED CT"},
    medication:{code:med,label:med,system:d.exposure.ingredient?"Ingredient":"RxNorm"},
    lab:{code:d.observation.code,label:d.observation.code,unit:d.observation.unit,system:"LOINC"},
    operator:op,threshold:d.observation.value,minAge:String(d.age.min_years),
    labTiming:d.observation.min_days===1?"later_calendar_day":"same_or_later_calendar_day"};
}

type Query = Record<string, string | undefined>;

interface Options {
  method?: string;
  body?: unknown;
  signal?: AbortSignal;
  query?: Query;
  headers?: Record<string,string>;
}

const enc = encodeURIComponent;

function retryAfter(response: Response) {
  const value = Number(response.headers.get("Retry-After"));
  return Number.isFinite(value) && value > 0 ? value : undefined;
}

/**
 * Rebuild execution responses from an allow-list. A suppressed or pending reply can never
 * carry a number into application memory, even if the server sends one by mistake.
 */
export function sanitizeExecution(status: number, raw: any, retry?: number): ExecutionResponse {
  const executionId = String(raw?.executionId ?? "");
  if (!executionId) throw new ApiError(503, "malformed_response");
  if (status === 202 || raw.outcome === "pending") {
    return { outcome: "pending", executionId, status: raw.status === "running" ? "running" : "queued", retryAfterSeconds: retry ?? raw.retryAfterSeconds };
  }
  if (raw.outcome === "suppressed") {
    return { outcome: "suppressed", executionId, snapshotId: raw.snapshotId, definition: raw.definition };
  }
  if (raw.outcome === "cancelled" || raw.outcome === "failed") return { outcome: raw.outcome, executionId };
  if (raw.outcome === "approved" && typeof raw.count === "string" && raw.definition) {
    return {
      outcome: "approved",
      executionId,
      snapshotId: raw.snapshotId,
      definition: raw.definition,
      computedAt: raw.computedAt,
      count: raw.count,
      denominator: typeof raw.denominator === "string" ? raw.denominator : undefined,
      attrition: raw.attrition,
      methods: raw.methods,
      verification: raw.verification,
      permittedActions: Array.isArray(raw.permittedActions) ? raw.permittedActions : [],
    };
  }
  throw new ApiError(503, "malformed_response");
}

export function createLiveAdapter(baseUrl: string, fetcher: typeof fetch = (...args) => fetch(...args)): ServiceAdapter {
  const base = baseUrl.replace(/\/$/, "");
  let csrf = "";

  async function send(path: string, { method = "GET", body, signal, query, headers: extra }: Options = {}) {
    const params = new URLSearchParams();
    for (const [key, value] of Object.entries(query ?? {})) if (value) params.set(key, value);
    const url = `${base}${path}${params.size ? `?${params}` : ""}`;
    const headers: Record<string, string> = { Accept: "application/json",...extra };
    if (body !== undefined) headers["Content-Type"] = body instanceof Blob ? "application/octet-stream" : "application/json";
    if (method !== "GET" && csrf) headers["X-CSRFToken"] = csrf;
    const response = await fetcher(url, {
      method,
      headers,
      signal,
      credentials: "include",
      cache: "no-store",
      body: body instanceof Blob ? body : body === undefined ? undefined : JSON.stringify(body),
    });
    if (!response.ok) {
      const problem = await response.json().catch(() => ({}));
      throw new ApiError(response.status, String(problem?.error ?? ""), {
        fieldErrors: problem?.fieldErrors,
        retryAfterSeconds: retryAfter(response),
      });
    }
    return response;
  }

  async function json<T>(path: string, options?: Options): Promise<T> {
    const response = await send(path, options);
    if (!response.headers.get("Content-Type")?.includes("json")) throw new ApiError(503, "not_a_service");
    return response.json() as Promise<T>;
  }

  async function command(path: string, body?: unknown, method = "POST") {
    await send(path, { method, body: body ?? {} });
  }

  let selected = "";
  let role = "";
  let activeCapabilities: Session["capabilities"] = [];
  const issued = new Map<string,string>();
  const pending = new Map<string,ExecutionRequest>();
  const savedDefinitions = new Map<string,string>();
  const W = () => {
    if (!selected) throw new ApiError(401, "authentication_required");
    return "/workspaces/" + enc(selected);
  };
  const get = (path:string, signal?:AbortSignal) => json<any>(W()+path,{signal});
  const post = (path:string, body:unknown={},signal?:AbortSignal, headers?:Record<string,string>) =>
    json<any>(W()+path,{method:"POST",body,signal,headers});
  const unavailable = async ():Promise<never> => { throw new ApiError(422,"unsupported"); };
  const upload = (id:string) => "/uploads/"+enc(id);
  const quality = (id:string) => "/runs/"+enc(id)+"/quality";
  const page = (items:any[]) => ({items,nextCursor:null});
  const sign = async (signal?:AbortSignal) => {
    const data = await json<any>("/session",{signal});
    signal?.throwIfAborted();
    csrf = data.csrf_token;
    return data.user;
  };
  const ticket = async (id:string,format:string) => {
    const r=await post("/reports/"+enc(id)+"/tickets",{format});
    if (!r.ticket) throw new ApiError(403,"withheld");
    issued.set(r.ticket,format);
    return {ticket:r.ticket,expiresAt:new Date(Date.now()+r.expires_in*1000).toISOString()};
  };
  async function result(id:string, signal?:AbortSignal):Promise<ExecutionResponse>{
    const path="/executions/"+enc(id);
    const ex=await get(path,signal);
    if(ex.id!==id) throw new ApiError(409,"execution_mismatch");
    if(["queued","running"].includes(ex.status))return sanitizeExecution(202,{executionId:id,status:ex.status});
    const request=pending.get(id);
    pending.delete(id);
    if(ex.status==="cancelled") return {executionId:id,outcome:"cancelled"};
    const r=await get(path+"/result",signal);
    if(request && request.snapshotId!==ex.snapshot_id) throw new ApiError(409,"snapshot_mismatch");
    const definition=request?.criteria ?? fromDefinition(ex.definition);
    if(r.status==="suppressed")return {outcome:"suppressed",executionId:id,snapshotId:ex.snapshot_id,definition};
    if(r.status!=="approved" || r.execution_id!==id || r.snapshot_id!==ex.snapshot_id ||
       !Number.isSafeInteger(r.count) || r.count<10) throw new ApiError(503,"invalid_result");
    return {outcome:"approved",executionId:id,snapshotId:r.snapshot_id,definition,
      count:String(r.count),computedAt:ex.completed_at,
      verification:ex.verification_status==="attested"
        ?{executionId:id,scope:"Dual-engine SQL & Python cross-check",status:"attested"}:undefined,
      permittedActions:activeCapabilities.includes("report.export")?["export"]:[],
      methods:["Ordinary profile · "+ex.verification_status]};
  }
  return {
    async getSession(signal) {
      try {
        const user=await sign(signal);
        if (!user?.mfa) {selected="";role="";activeCapabilities=[];pending.clear();issued.clear();savedDefinitions.clear();return null;}
        const {items}=await json<any>("/workspaces",{signal});
        signal?.throwIfAborted();
        const memberships:Membership[]=items.map((m:any)=>({id:m.workspace_id,name:m.workspace__name,role:m.role}));
        const active=items.find((m:any)=>m.workspace_id===selected) ?? items[0];
        if(!active) throw new ApiError(403,"no_workspace");
        selected=active.workspace_id;
        role=active.role;
        const capabilities:Session["capabilities"]=Array.isArray(active.capabilities)?active.capabilities:[];
        activeCapabilities=capabilities;
        return {user,workspace:{id:active.workspace_id,name:active.workspace__name},role,memberships,capabilities,csrfToken:csrf};
      } catch(e) {
        if(e instanceof ApiError && e.status===401) {
          selected=role="";activeCapabilities=[];pending.clear();issued.clear();savedDefinitions.clear();
          try { Object.keys(sessionStorage).filter(k=>k.startsWith("aegis.upload:")).forEach(k=>sessionStorage.removeItem(k)); } catch {}
          return null;
        }
        throw e;
      }
    },
    async signup({email,name,password}){
      const res=await json<any>("/auth/signup",{method:"POST",body:{email,name,password}});
      return {signedIn:res?.status==="signed_in"};
    },
    async login(input) {
      const res=await json<any>("/auth/login",{method:"POST",body:input});
      if (res?.mfa_required===false) return {status:"signed_in"};
      const user=await sign();
      if (!user) throw new ApiError(401);
      let secret:string|undefined;
      if(!user.factor_enrolled){
        const setup=await json<any>("/auth/mfa/setup",{method:"POST",body:{password:input.password}});
        secret=new URL(setup.provisioning_uri).searchParams.get("secret") ?? undefined;
      }
      return {status:"mfa_required",challengeId:"session",secret};
    },
    async verifyMfa({code}){
      const r=await json<any>(/^\d{6}$/.test(code)?"/auth/mfa/confirm":"/auth/mfa/recovery",{method:"POST",body:{code}});
      return r.recovery_codes;
    },
    verifyEmail: ({code,password})=>command("/auth/verify",{token:code,password}),
    recover: input=>command("/auth/recover",input),
    resetPassword: input=>command("/auth/recover/confirm",input),
    async logout(){
      await command("/auth/logout");
      selected=role=csrf="";
      activeCapabilities=[];
      pending.clear();issued.clear();savedDefinitions.clear();
      try { Object.keys(sessionStorage).filter(k=>k.startsWith("aegis.upload:")).forEach(k=>sessionStorage.removeItem(k)); } catch {}
      await sign();
    },
    async selectWorkspace(id){
      selected=id;activeCapabilities=[];pending.clear();issued.clear();savedDefinitions.clear();
      try { Object.keys(sessionStorage).filter(k=>k.startsWith("aegis.upload:")).forEach(k=>sessionStorage.removeItem(k)); } catch {}
    },
    inspectInvitation:(token,signal)=>json("/invitations/inspect",{method:"POST",body:{token},signal}),
    acceptInvitation:token=>command("/invitations/accept",{token}),
    getAccount:signal=>json("/account",{signal}),
    updateProfile:input=>command("/account",input,"PATCH"),
    changePassword:input=>command("/account/password",input),
    revokeSession:unavailable,
    async getWorkspaceSettings(signal){
      const raw=await get("/settings",signal);
      return {
        ...raw,
        grants:(raw.grants??[]).map((g:any)=>({
          id:g.id,membershipId:g.membership_id,email:g.email,datasetId:g.dataset_id??null,
          canQuality:!!g.can_quality,canResearch:!!g.can_research,canExport:!!g.can_export,expiresAt:g.expires_at??null,
        })),
      };
    },
    createWorkspace:name=>json("/workspaces",{method:"POST",body:{name}}),
    inviteMember:input=>post("/invitations",input),
    revokeInvitation:id=>post("/invitations/"+enc(id)+"/revoke"),
    changeRole:(id,newRole)=>post("/members/"+enc(id)+"/role",{role:newRole}),
    removeMember:id=>command(W()+"/members/"+enc(id),{},"DELETE"),
    createGrant:({membershipId,datasetId,canQuality,canResearch,canExport,expiresHours})=>
      post("/grants",{membership_id:membershipId,dataset_id:datasetId||null,can_quality:canQuality,can_research:canResearch,can_export:canExport,expires_hours:expiresHours}),
    revokeGrant:id=>post("/grants/"+enc(id)+"/revoke"),
    async listDatasets(query,signal){
      const {items}=await get("/datasets",signal);
      return page(items.map(dataset).filter((d:DatasetSummary)=>
        (!query.q || d.name.toLowerCase().includes(query.q.toLowerCase()))&&(!query.state||d.state===query.state)));
    },
    async getDataset(id,signal){
      const [d,snaps]=await Promise.all([get("/datasets/"+enc(id),signal),get("/snapshots",signal)]);
      const versions=d.versions.map((v:any,i:number)=>{
        const s=snaps.items.find((s:any)=>s.source_import_id===v.id);
        const active=!!s && s.id===d.active_snapshot_id;
        return {id:v.id,runId:v.id,snapshotId:s?.id,active,version:String(d.versions.length-i),
          createdAt:v.created_at,state:active?"active":datasetState(s?.status??v.status),notes:s?.reason||s?.status||v.reason||v.status,
          publishable:["candidate","baseline"].includes(v.status)&&!["staging","processing","published"].includes(s?.status)};
      });
      return {...dataset({...d,latest_status:d.versions[0]?.status}),purpose:d.purpose,sourceDeclaration:d.source,
        activeSnapshotId:d.active_snapshot_id??undefined,
        activeVersion:versions.find((v:any)=>v.active)?.version,versions,
        permittedActions:Array.isArray(d.permitted_actions)?d.permitted_actions:[]};
    },
    async publishVersion(_id,version,previous){await post("/runs/"+enc(version)+"/publish",{profile:"ordinary",expected_previous:previous??null});},
    withdrawSnapshot:id=>post("/snapshots/"+enc(id)+"/withdraw",{confirm:true}),
    archiveDataset:id=>command(W()+"/datasets/"+enc(id)+"/archive",{confirm:true}),
    restoreDataset:id=>command(W()+"/datasets/"+enc(id)+"/restore",{confirm:true}),
    deleteDataset:id=>command(W()+"/datasets/"+enc(id),{confirm:true},"DELETE"),
    getUploadCapabilities:signal=>get("/uploads/capabilities",signal),
    async createUpload(request,signal){
      if(request.workspaceId!==selected)throw new ApiError(409,"workspace_changed");
      const files:Record<string,unknown>={};
      for(const f of request.files){
        if(!f.file) throw new ApiError(422,"file_required");
        files[filename(f.role)]={size:f.size,sha256:await hashBlob(f.file,signal)};
      }
      if(request.workspaceId!==selected)throw new ApiError(409,"workspace_changed");
      const payload:Record<string,unknown>={purpose:request.purpose,source:request.sourceDeclaration,
        synthetic:true,profile:request.profile,files};
      if(request.datasetId)payload.dataset_id=request.datasetId; else payload.name=request.name;
      const r=await post("/uploads",payload,signal,{"Idempotency-Key":request.requestId??crypto.randomUUID()});
      return uploadSession(r);
    },
    async getUpload(id,signal){return uploadSession(await get(upload(id),signal));},
    async authorizePart(id,role,part,signal,digest){
      const path=W()+upload(id)+"/parts";
      const r=await json<any>(path+"/authorize",{method:"POST",body:{role:filename(role),number:part,sha256:digest},signal});
      return {url:path,method:"PUT",headers:{"Upload-Authorization":r.authorization}};
    },
    async transferPart(auth: PartAuthorization,body,signal){
      if(!auth.url.startsWith(W()+"/uploads/"))throw new ApiError(409,"workspace_changed");
      await send(auth.url,{method:"PUT",signal,body,headers:auth.headers});
    },
    async completeUpload(id){return {runId:(await post(upload(id)+"/complete")).id};},
    cancelUpload:id=>post(upload(id)+"/cancel"),
    async listRuns(filters,signal){
      const {items}=await get("/runs",signal);
      const age=filters.since?({"24h":1,"7d":7,"30d":30}[filters.since]*86400000):Infinity;
      return page(items.map(run).filter((r:RunSummary)=>(!filters.type||r.type===filters.type)&&
        (!filters.status||r.status===filters.status)&&(!filters.datasetId||r.datasetId===filters.datasetId)&&
        Date.now()-Date.parse(r.startedAt)<=age));
    },
    async getRun(type,id,signal){
      const data=await get(type==="import"?quality(id):"/executions/"+enc(id),signal);
      const r=run({...data,type});
      const actions:RunDetail["permittedActions"]=[];
      if(type==="research" || data.own){
        if(["queued","running","uploading","inspecting","processing","inspection_pending"].includes(data.status))actions.push("cancel");
        if(data.status==="inspection_pending"&&data.attempt<3)actions.push("retry");
      }
      return {...r,permittedActions:actions,stateVersion:data.status,
        stages:[{name:data.status,status:r.status==="succeeded"?"done":r.status==="running"?"current":r.status==="queued"?"pending":"failed"}],
        attempts:data.attempt?[{number:data.attempt,status:r.status,startedAt:r.startedAt}]:[],
        issues:data.reason?[{code:data.reason,message:data.reason.replaceAll("_"," ")}]:[],researchId:data.question_id};
    },
    cancelRun:(type,id)=>post((type==="import"?upload(id):"/executions/"+enc(id))+"/cancel"),
    retryRun:(type,id)=>type==="import"?post(upload(id)+"/retry"):unavailable(),
    async getQuality(id,signal){
      const {quality:q,inspection,status,explanation,can_approve_baseline}=await get(quality(id),signal);
      const evidence=(summary?:string)=>({availability:summary?"available" as const:"unavailable" as const,summary:summary??""});
      const readyText=explanation?.summary ? `${status} — ${explanation.summary} ${explanation.next_step ?? ""}`.trim() : status;
      const meds=q.files?.["medications.csv"];
      const verifiedState=["candidate","baseline"].includes(status);
      return {runId:id,security:evidence(inspection.scanner),
        reconciliation:evidence(q.files?"Source ordinals reconciled by the intake worker.":undefined),
        categories:Object.entries(q.files??{}).flatMap(([name,totals])=>Object.entries(totals as object).map(([key,n])=>({
          label:name+" · "+key,value:String(n),availability:"available" as const}))),
        findings:(q.review??[]).map((rule:string)=>({rule,disposition:"Review required",measure:{label:rule,availability:"unavailable"}})),
        structuralReadiness:evidence(readyText),questionEvidence:evidence(),
        drift:evidence(q.baseline?"Compared with reviewed baseline":"Absolute checks only"),
        mappingCoverage:meds?evidence(`Medications accepted: ${meds.accepted??0} · held: ${meds.held??0}`):undefined,
        dateShift:verifiedState?evidence("Deterministic scoped per-person date-shifting (A1) active."):undefined,
        independentChecks:verifiedState?evidence("Dual-engine SQL & Python cross-check active on published snapshots."):undefined,
        canApproveBaseline:!!can_approve_baseline};
    },
    async getQualitySummary(id,language="en",signal){
      const qs=new URLSearchParams();
      if(language)qs.set("language",language);
      return get("/runs/"+enc(id)+"/summary"+(qs.size?"?"+qs:""),signal);
    },
    approveBaseline:id=>post("/runs/"+enc(id)+"/baseline",{confirm:true}),
    async listTerminology(signal){
      const {items}=await get("/terminology",signal);
      return items.map((t:any)=>({id:t.id,name:t.name,version:t.version,digest:t.digest,status:t.status,createdAt:t.created_at,approvedAt:t.approved_at??null}));
    },
    approveTerminology:id=>post("/terminology/"+enc(id)+"/approve",{confirm:true}),
    revokeTerminology:id=>post("/terminology/"+enc(id)+"/revoke"),
    async getResearchOptions(signal){
      const [ds,ss]=await Promise.all([get("/datasets",signal),get("/snapshots",signal)]);
      return {operators:["gt","gte","lt","lte"],labTimings:["later_calendar_day","same_or_later_calendar_day"],
        datasets:ds.items.map((d:any)=>({id:d.id,name:d.name,snapshots:ss.items.filter((s:any)=>
          s.dataset_id===d.id&&s.status==="published").map((s:any)=>({id:s.id,label:s.published_at+" · "+s.id.slice(0,8)+(s.capabilities?.dictionary_approved?"":" · Draft dictionary")}))}))};
    },
    async listSavedResearch(signal){
      const {items}=await get("/research",signal);
      return items.map((q:any)=>({id:q.id,name:q.name,createdAt:q.created_at}));
    },
    async searchConcepts(field,q,signal,snapshot){
      if(!snapshot)return [];
      const domain={diagnosis:"diagnosis",medication:"exposure",lab:"observation"}[field];
      const r=await get("/snapshots/"+enc(snapshot)+"/concepts?"+new URLSearchParams({domain,q}),signal);
      return r.items.map((c:any)=>({label:c.label,unit:c.unit,system:c.system??"Ingredient",code:c.ingredient??c.code}));
    },
    async validateResearch(r,signal){
      const res=await post("/research/validate",{definition:definition(r.criteria)},signal);
      const p=res.preview;
      return {
        explanation:res.summary,
        preview:p?{population:p.population,hasDiagnosis:!!p.has_diagnosis,hasExposure:!!p.has_exposure,
          hasAge:!!p.has_age,hasObservation:!!p.has_observation}:undefined,
      };
    },
    async getResearch(id,signal){
      const q=await get("/research/"+enc(id),signal);
      const v=q.revisions[0];
      const criteria=fromDefinition(v.definition);
      savedDefinitions.set(v.id,JSON.stringify(definition(criteria)));
      return {title:q.name,id:q.id,revision:v.id,datasetId:"",snapshotId:"",criteria};
    },
    async saveResearch(r){
      const title=r.title||"Cohort question";
      const v=await post(r.researchId?"/research/"+enc(r.researchId)+"/versions":"/research",
        {name:title,definition:definition(r.criteria)});
      savedDefinitions.set(v.revision_id,JSON.stringify(definition(r.criteria)));
      return {...r,title,id:v.id,revision:v.revision_id};
    },
    async execute(r,signal){
      const d=definition(r.criteria);
      const saved = r.revision && savedDefinitions.get(r.revision)===JSON.stringify(d);
      const ex=await post(saved?"/research/"+enc(r.revision!)+"/execute":"/query/count",
        {snapshot_id:r.snapshotId,definition:saved?undefined:d,profile:"ordinary"},signal,
        {"Idempotency-Key":crypto.randomUUID(),Prefer:"respond-async"});
      const execId=ex.id??ex.execution_id;
      if(!execId)throw new ApiError(503,"missing_execution");
      if(pending.size>=32)pending.delete(pending.keys().next().value!);
      pending.set(execId,r);
      if(["approved","suppressed"].includes(ex.status))return result(execId,signal);
      return sanitizeExecution(202,{executionId:execId,status:ex.status});
    },
    getExecution:result,
    async createExportTicket(id){
      const doc=await post("/reports",{execution_id:id});
      if(doc.release?.status!=="approved")throw new ApiError(403,"withheld");
      return ticket(doc.report_id,"csv");
    },
    async listReports(_,signal){
      const {items}=await get("/reports",signal);
      return page(items.map((r:any)=>({id:r.id,title:"Cohort report · "+r.id.slice(0,8),revision:String(r.execution__revision__revision_number),createdAt:r.created_at,status:"check on open"})));
    },
    async getReport(id,signal){
      const r=await get("/reports/"+enc(id),signal);
      if(!r.report_id)throw new ApiError(403,"withheld");
      const approved=r.release.status==="approved" && Number.isSafeInteger(r.release.count)&&r.release.count>=10;
      return {id,title:"Cohort report",revision:r.revision_id,createdAt:r.created_at,status:approved?"available":"withheld",
        snapshot:r.snapshot_id,methods:[r.question_summary],limitations:r.limitations,verificationScope:r.verification_status,
        results:[{label:"Distinct patients",availability:approved?"available":"withheld",value:approved?String(r.release.count):undefined}],
        formats:approved?["csv","json"]:[],history:[],reproducibility:[{name:"Ruleset",value:r.ruleset},{name:"Dictionary",value:r.dictionary_digest}]};
    },
    createReportTicket:ticket,
    async redeemTicket(token){
      const format=issued.get(token)??"csv";
      issued.delete(token);
      const response=await send(W()+"/downloads",{method:"POST",body:{ticket:token,format}});
      if(!response.headers.get("Content-Disposition")?.startsWith("attachment;"))throw new ApiError(403,"withheld");
      return response.blob();
    },
    askAssistant:({message,language="auto"},signal)=>post("/chat",{message,language},signal),
  };
}
