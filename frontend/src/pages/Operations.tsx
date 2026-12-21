import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, useEffect, useRef } from "react";
import { Badge, Button, Card, ConfirmButton, ErrorText, Field, Input, Notice, PageHeader, QueryState, Select, Table, Tabs, Textarea } from "../components/ui";
import { api, fmtDate, fmtUtc, fmtXaf } from "../lib/api";
import { useApp } from "../lib/app";
import { Link } from "react-router-dom";

const hospitalNow = () => new Date(Date.now()+3600000).toISOString().slice(0,19); // Cameroon, UTC+1
const today = () => hospitalNow().slice(0,10);
const newKey = () => `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 10)}`;

// ------------------------------------------------------------------ Appointments
function Slots() {
  const { can } = useApp();
  const qc = useQueryClient();
  const deps = useQuery({ queryKey: ["departments"], queryFn: () => api("/departments") });
  const [department, setDepartment] = useState("");
  const [from, setFrom] = useState(today());
  const q = useQuery({ queryKey: ["slots", department, from], queryFn: () => api(`/appointments/slots?days=7&date_from=${from}${department ? `&department=${department}` : ""}`) });
  const [booking, setBooking] = useState<any | null>(null);
  const [patient, setPatient] = useState({ name: "", phone: "+237", key: newKey() });
  const [create, setCreate] = useState({ department_id: "", specialist: "", day: today(), times: "09:00, 10:30, 14:00", capacity: 1 });
  const refresh = () => { qc.invalidateQueries({ queryKey: ["slots"] }); qc.invalidateQueries({ queryKey: ["appointments"] }); };
  const book = useMutation({
    mutationFn: () => api("/appointments", { body: { slot_id: booking.id, patient_name: patient.name, phone: patient.phone, idempotency_key: patient.key } }),
    onSuccess: () => { setBooking(null); setPatient({ name: "", phone: "+237", key: newKey() }); refresh(); },
  });
  const addSlots = useMutation({
    mutationFn: () => api("/appointments/slots", { body: { ...create, capacity: Number(create.capacity), times: create.times.split(",").map((t) => t.trim()).filter(Boolean) } }),
    onSuccess: refresh,
  });
  const manage = can("appointments.manage");
  return (
    <div className="space-y-4">
      {book.data && <Notice tone="green">Booking confirmed · {book.data.ref} · {fmtDate(book.data.start_at)}</Notice>}
      <Card title="Available time slots (next 7 days, hospital local time)" actions={<>
        <Select aria-label="Department" value={department} onChange={(e) => setDepartment(e.target.value)}><option value="">All departments</option>{deps.data?.items?.map((d: any) => <option key={d.id} value={d.code}>{d.name_en}</option>)}</Select>
        <Input aria-label="From date" type="date" value={from} onChange={(e) => setFrom(e.target.value)} /></>}>
        <QueryState q={q} empty={!q.data?.items?.length}>
          <Table head={["When", "Department", "Specialist", "Category", "Booked / capacity", ""]}>
            {q.data?.items?.map((s: any) => (
              <tr key={s.id}>
                <td>{fmtDate(s.start_at)}</td><td>{s.department}</td><td>{s.specialist || "—"}</td><td>{s.category}</td>
                <td>{s.booked_count} / {s.capacity} {s.booked_count >= s.capacity && <Badge tone="red">full</Badge>}</td>
                <td>{manage && s.booked_count < s.capacity && <Button size="sm" disabled={!!booking || s.start_at<=hospitalNow()} onClick={() => {book.reset();setBooking(s)}}>Book</Button>}</td>
              </tr>
            ))}
          </Table>
        </QueryState>
      </Card>
      {booking && (
        <Card title={`Book ${booking.department} — ${fmtDate(booking.start_at)}`} actions={<Button size="sm" disabled={book.isPending} onClick={() => {setBooking(null);setPatient({name:"",phone:"+237",key:newKey()})}}>Close</Button>}>
          <form className="grid gap-3 md:grid-cols-3" onSubmit={(e) => { e.preventDefault(); book.mutate(); }}>
            <Field label="Patient full name"><Input autoFocus required minLength={2} maxLength={80} value={patient.name} onChange={(e) => setPatient({ ...patient, name: e.target.value })} /></Field>
            <Field label="Phone (international format)"><Input required pattern="\+?\d{8,15}" value={patient.phone} onChange={(e) => setPatient({ ...patient, phone: e.target.value })} /></Field>
            <div className="flex items-end"><Button type="submit" variant="primary" disabled={book.isPending}>Confirm booking</Button></div>
          </form>
          <ErrorText error={book.error} />
        </Card>
      )}
      {manage && (
        <Card title="Create time slots">
          <form className="grid gap-3 md:grid-cols-5" onSubmit={(e) => { e.preventDefault(); addSlots.mutate(); }}>
            <Field label="Department"><Select required value={create.department_id} onChange={(e) => setCreate({ ...create, department_id: e.target.value })}><option value="">Select…</option>{deps.data?.items?.map((d: any) => <option key={d.id} value={d.id}>{d.name_en}</option>)}</Select></Field>
            <Field label="Specialist"><Input value={create.specialist} onChange={(e) => setCreate({ ...create, specialist: e.target.value })} /></Field>
            <Field label="Day"><Input type="date" min={today()} required value={create.day} onChange={(e) => setCreate({ ...create, day: e.target.value })} /></Field>
            <Field label="Times (HH:MM, comma-separated)"><Input required value={create.times} onChange={(e) => setCreate({ ...create, times: e.target.value })} /></Field>
            <Field label="Capacity per slot"><Input type="number" min={1} max={50} value={create.capacity} onChange={(e) => setCreate({ ...create, capacity: Number(e.target.value) })} /></Field>
            <div className="flex items-center gap-3 md:col-span-5"><Button type="submit" variant="primary" disabled={addSlots.isPending}>Create slots</Button>
              {addSlots.data && <span className="text-sm text-slate-600 dark:text-slate-300">{addSlots.data.created} slot(s) created.</span>}<ErrorText error={addSlots.error} /></div>
          </form>
        </Card>
      )}
    </div>
  );
}

type Appointment = {ref:string;department:string;patient_name:string;start_at:string};
type Slot = {id:string;start_at:string;specialist:string;capacity:number;booked_count:number};

function Reschedule({record,close,done}:{record:Appointment;close:()=>void;done:(message:string)=>void}){
  const modal=useRef<HTMLDialogElement>(null);
  const [day,setDay]=useState(today());
  const [id,setId]=useState("");
  const slots=useQuery({
    queryKey:["slots",record.department,day],enabled:day>=today(),
    queryFn:({signal})=>api<{items:Slot[]}>(`/appointments/slots?days=7&date_from=${day}&department=${encodeURIComponent(record.department)}`,{signal})
  });
  const available=slots.data?.items.filter(slot=>slot.start_at>hospitalNow() && slot.start_at!==record.start_at && slot.booked_count<slot.capacity)??[];
  const selected=available.find(slot=>slot.id===id);
  const move=useMutation({
    mutationFn:()=>api(`/appointments/${record.ref}/reschedule`,{body:{new_slot_id:id}}),
    onSuccess:()=>done(`Appointment ${record.ref} rescheduled. Check communication with the patient.`),
    onError:()=>{slots.refetch()}
  });
  useEffect(()=>{modal.current?.showModal()},[]);
  return <dialog ref={modal} aria-label="Reschedule appointment" onCancel={e=>{if(move.isPending)e.preventDefault()}} onClose={close}>
    <div className="space-y-4">
      <h2 className="font-semibold">Reschedule appointment</h2>
      <p className="text-sm">{record.ref} · {record.patient_name}<br/>{record.department} · {fmtDate(record.start_at)}</p>
      <Field label="Week starting" hint="Times are shown in Cameroon local time.">
        <Input required type="date" min={today()} disabled={move.isPending} value={day} onChange={e=>{setDay(e.target.value);setId("")}}/>
      </Field>
      {day<today()?<Notice>Choose today or a future date.</Notice>:<QueryState q={slots}>
        {available.length?<Field label="New appointment">
          <Select value={id} disabled={move.isPending} onChange={e=>setId(e.target.value)}>
            <option value="">Select a time</option>
            {available.map(slot=><option key={slot.id} value={slot.id}>{fmtDate(slot.start_at)} · {slot.specialist||record.department}</option>)}
          </Select>
        </Field>:<Notice>No available times this week. Select another date.</Notice>}
      </QueryState>}
      <ErrorText error={move.error}/>
      <div className="flex flex-wrap gap-2">
        <Button disabled={move.isPending} onClick={close}>Keep appointment</Button>
        <Button variant="primary" disabled={!selected||slots.isError||move.isPending||day<today()} onClick={()=>move.mutate()}>Confirm reschedule</Button>
      </div>
    </div>
  </dialog>;
}

function AppointmentList() {
  const [moving,setMoving]=useState<Appointment|null>(null);
  const [message,setMessage]=useState("");
  const { can } = useApp();
  const qc = useQueryClient();
  const [status, setStatus] = useState("booked");
  const q = useQuery({ queryKey: ["appointments", status], queryFn: () => api(`/appointments?limit=200${status ? `&status=${status}` : ""}`) });
  const cancel = useMutation({ mutationFn: (ref: string) => api(`/appointments/${ref}/cancel`, { method: "POST" }), onSuccess: () => { qc.invalidateQueries({ queryKey: ["appointments"] }); qc.invalidateQueries({ queryKey: ["slots"] }); } });
  return (
    <Card title="Appointments" actions={<Select aria-label="Status" value={status} onChange={(e) => setStatus(e.target.value)}><option value="booked">Booked</option><option value="cancelled">Cancelled</option><option value="">All</option></Select>}>
      <ErrorText error={cancel.error} />
      {message && <Notice tone="green">{message}</Notice>}
      {moving && <Reschedule record={moving} close={()=>setMoving(null)} done={msg=>{
        setMessage(msg);setMoving(null);
        qc.invalidateQueries({queryKey:["appointments"]});qc.invalidateQueries({queryKey:["slots"]});
      }}/> }
      <QueryState q={q} empty={!q.data?.items?.length}>
        <Table head={["Reference", "Patient", "Phone", "When", "Department", "Booked by", "Status", ""]}>
          {q.data?.items?.map((a: any) => (
            <tr key={a.ref}>
              <td className="font-mono text-xs">{a.ref}</td><td>{a.patient_name} {a.is_synthetic && <Badge tone="amber">synthetic</Badge>}</td><td>{a.contact_phone}</td>
              <td>{fmtDate(a.start_at)}</td><td>{a.department}</td><td>{a.source === "ai" ? "AI assistant" : "Staff"}</td><td><Badge>{a.status}</Badge></td>
              <td>{can("appointments.manage") && a.status === "booked" && <div className="flex gap-2"><Button size="sm" disabled={cancel.isPending} onClick={()=>{setMessage("");setMoving(a)}}>Reschedule</Button><ConfirmButton disabled={cancel.isPending} variant="danger" label="Cancel" message={`Cancel appointment ${a.ref} for ${a.patient_name}? The patient is not notified automatically.`} onConfirm={() => {setMessage("");cancel.mutate(a.ref,{onSuccess:()=>setMessage(`Appointment ${a.ref} cancelled.`)})}} /></div>}</td>
            </tr>
          ))}
        </Table>
      </QueryState>
    </Card>
  );
}

export function Appointments() {
  const tabs = ["Appointments", "Time slots"] as const;
  const [tab, setTab] = useState<(typeof tabs)[number]>("Appointments");
  return (
    <>
      <PageHeader title="Appointments" />
      <Tabs tabs={tabs} value={tab} onChange={setTab} />
      {tab === "Appointments" ? <AppointmentList /> : <Slots />}
    </>
  );
}

// ------------------------------------------------------------------ Services & pricing
export function Services() {
  const { can } = useApp();
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["services"], queryFn: () => api("/services") });
  const deps = useQuery({ queryKey: ["departments"], queryFn: () => api("/departments") });
  const [svc, setSvc] = useState({ department_id: "", name_en: "", name_fr: "", kind: "consultation" });
  const [price, setPrice] = useState({ service_id: "", category: "Standard", price_type: "fixed", amount_xaf: "", effective_from: today() });
  const refresh = () => qc.invalidateQueries({ queryKey: ["services"] });
  const addSvc = useMutation({ mutationFn: () => api("/services", { body: svc }), onSuccess: () => { setSvc({ ...svc, name_en: "", name_fr: "" }); refresh(); } });
  const addPrice = useMutation({
    mutationFn: () => api(`/services/${price.service_id}/prices`, { body: { category: price.category, price_type: price.price_type, effective_from: price.effective_from, amount_xaf: price.price_type === "assessment" ? null : Number(price.amount_xaf) } }),
    onSuccess: () => { setPrice({ ...price, amount_xaf: "" }); refresh(); },
  });
  const act = useMutation({ mutationFn: (path: string) => api(path, { method: "POST" }), onSuccess: refresh });
  const anyIllustrative = q.data?.items?.some((s: any) => s.prices.some((p: any) => p.is_illustrative));
  return (
    <>
      <PageHeader title="Services &amp; Pricing" />
      {anyIllustrative && <div className="mb-4"><Notice>Prices marked “illustrative” are demonstration values, not official MICEI tariffs. Replace them with approved prices before go-live.</Notice></div>}
      <Card title={`Service catalogue (${q.data?.currency ?? "XAF"})`}>
        <ErrorText error={act.error} />
        <QueryState q={q} empty={!q.data?.items?.length}>
          <Table head={["Service", "Department", "Type", "Prices"]}>
            {q.data?.items?.map((s: any) => (
              <tr key={s.id}>
                <td><div className="font-medium">{s.name_en}</div><div className="text-xs text-slate-500">{s.name_fr}</div></td><td>{s.department_name}</td><td>{s.kind}</td>
                <td><ul className="space-y-1">
                  {!s.prices.length && <li className="text-xs text-slate-500">No price recorded</li>}
                  {s.prices.map((p: any) => (
                    <li key={p.id} className="flex flex-wrap items-center gap-1.5 text-xs">
                      <span className="w-28 font-medium">{p.category}</span>
                      <span className="w-40">{p.price_type === "assessment" ? "after individual assessment" : `${fmtXaf(p.amount_xaf)}${p.price_type === "estimate" ? " (estimate)" : ""}`}</span>
                      <span className="text-slate-500">from {p.effective_from}</span><Badge>{p.status}</Badge>{p.is_illustrative && <Badge tone="amber">illustrative</Badge>}
                      {can("pricing.approve") && p.status === "draft" && <ConfirmButton label="Approve" message="Once approved and effective, the AI will quote this price to patients." onConfirm={() => act.mutate(`/prices/${p.id}/approve`)} />}
                      {can("pricing.approve") && p.status === "approved" && <ConfirmButton label="Retire" message="The AI will stop quoting this price." onConfirm={() => act.mutate(`/prices/${p.id}/retire`)} />}
                    </li>
                  ))}
                </ul></td>
              </tr>
            ))}
          </Table>
        </QueryState>
      </Card>
      {can("services.manage") && (
        <div className="mt-4 grid gap-4 lg:grid-cols-2">
          <Card title="Add a service">
            <form className="grid gap-3 sm:grid-cols-2" onSubmit={(e) => { e.preventDefault(); addSvc.mutate(); }}>
              <Field label="Department"><Select required value={svc.department_id} onChange={(e) => setSvc({ ...svc, department_id: e.target.value })}><option value="">Select…</option>{deps.data?.items?.map((d: any) => <option key={d.id} value={d.id}>{d.name_en}</option>)}</Select></Field>
              <Field label="Type"><Select value={svc.kind} onChange={(e) => setSvc({ ...svc, kind: e.target.value })}>{["consultation", "diagnostic", "surgery", "optical", "pharmacy", "laboratory", "other"].map((k) => <option key={k}>{k}</option>)}</Select></Field>
              <Field label="Name (English)"><Input required minLength={2} value={svc.name_en} onChange={(e) => setSvc({ ...svc, name_en: e.target.value })} /></Field>
              <Field label="Nom (français)"><Input required minLength={2} value={svc.name_fr} onChange={(e) => setSvc({ ...svc, name_fr: e.target.value })} /></Field>
              <div className="flex items-center gap-3 sm:col-span-2"><Button type="submit" variant="primary" disabled={addSvc.isPending}>Add service</Button><ErrorText error={addSvc.error} /></div>
            </form>
          </Card>
          <Card title="Propose a price (draft until approved)">
            <form className="grid gap-3 sm:grid-cols-2" onSubmit={(e) => { e.preventDefault(); addPrice.mutate(); }}>
              <Field label="Service"><Select required value={price.service_id} onChange={(e) => setPrice({ ...price, service_id: e.target.value })}><option value="">Select…</option>{q.data?.items?.map((s: any) => <option key={s.id} value={s.id}>{s.name_en}</option>)}</Select></Field>
              <Field label="Category"><Input list="price-categories" required value={price.category} onChange={(e) => setPrice({ ...price, category: e.target.value })} />
                <datalist id="price-categories">{q.data?.price_categories?.map((c: string) => <option key={c} value={c} />)}</datalist></Field>
              <Field label="Price type"><Select value={price.price_type} onChange={(e) => setPrice({ ...price, price_type: e.target.value })}><option value="fixed">Fixed fee</option><option value="estimate">Estimated cost</option><option value="assessment">Set after individual assessment</option></Select></Field>
              {price.price_type !== "assessment" && <Field label="Amount (FCFA)"><Input type="number" min={0} required value={price.amount_xaf} onChange={(e) => setPrice({ ...price, amount_xaf: e.target.value })} /></Field>}
              <Field label="Effective from"><Input type="date" required value={price.effective_from} onChange={(e) => setPrice({ ...price, effective_from: e.target.value })} /></Field>
              <div className="flex items-center gap-3 sm:col-span-2"><Button type="submit" variant="primary" disabled={addPrice.isPending}>Save draft price</Button><ErrorText error={addPrice.error} /></div>
            </form>
          </Card>
        </div>
      )}
    </>
  );
}

// ------------------------------------------------------------------ Patient Feedback
export function PatientFeedback() {
  const [page, setPage] = useState(0);
  const q = useQuery({ queryKey: ["feedback", page], queryFn: () => api(`/feedback?limit=50&offset=${page * 50}`) });
  const d = q.data;

  const STAR_COLORS = ["", "#f43f5e", "#fb923c", "#f59e0b", "#22c55e", "#10b981"];
  const starBar = (rating: number, count: number, total: number) => {
    const pct = total ? Math.round((count / total) * 100) : 0;
    return (
      <div key={rating} style={{ display:"flex", alignItems:"center", gap:10, marginBottom:6 }}>
        <span style={{ fontSize:12, minWidth:12, color:"var(--muted)" }}>{rating}</span>
        <span style={{ fontSize:14 }}>{"★".repeat(rating)}</span>
        <div style={{ flex:1, height:8, background:"var(--canvas)", borderRadius:4, overflow:"hidden" }}>
          <div style={{ width:`${pct}%`, height:"100%", background:STAR_COLORS[rating], borderRadius:4, transition:"width .4s" }}/>
        </div>
        <span style={{ fontSize:12, minWidth:40, textAlign:"right", color:"var(--muted)", fontVariantNumeric:"tabular-nums" }}>{count} ({pct}%)</span>
      </div>
    );
  };

  return (
    <>
      <PageHeader title="Patient Feedback" />
      <QueryState q={q}>
        {d && (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
              <div className="stat-card"><div className="stat-label">Total responses</div><div className="stat-value">{d.responses.toLocaleString()}</div></div>
              <div className="stat-card"><div className="stat-label">Average rating</div>
                <div className="stat-value" style={{ color: d.average >= 4 ? "#10b981" : d.average >= 3 ? "#f59e0b" : "#f43f5e" }}>
                  {d.average != null ? `${d.average} / 5` : "—"}
                </div>
              </div>
              <div className="stat-card"><div className="stat-label">Positive (4–5 ★)</div>
                <div className="stat-value">{d.responses ? Math.round(((d.distribution["4"]||0)+(d.distribution["5"]||0))/d.responses*100)+"%" : "—"}</div>
              </div>
              <div className="stat-card"><div className="stat-label">Critical (1–2 ★)</div>
                <div className="stat-value" style={{ color:"var(--danger)" }}>{d.responses ? Math.round(((d.distribution["1"]||0)+(d.distribution["2"]||0))/d.responses*100)+"%" : "—"}</div>
              </div>
            </div>

            <div className="grid gap-4 lg:grid-cols-[320px_1fr]">
              <Card title="Rating distribution">
                {!d.responses ? <p className="py-4 text-center text-sm text-slate-500">No responses yet.</p> :
                  <div style={{ padding:"8px 4px" }}>
                    {[5,4,3,2,1].map(r => starBar(r, d.distribution[String(r)] || 0, d.responses))}
                  </div>}
              </Card>

              <Card title={`Recent responses (${d.responses} total)`}>
                {!d.items?.length ? <p className="py-4 text-center text-sm text-slate-500">No feedback yet.</p> :
                  <Table head={["Rating","When","Conversation",""]}>
                    {d.items.map((r: any) => (
                      <tr key={r.id}>
                        <td>
                          <span style={{ color:STAR_COLORS[r.rating], fontWeight:700 }}>{"★".repeat(r.rating)}</span>
                          <span style={{ color:"var(--muted)", marginLeft:4 }}>{"☆".repeat(5-r.rating)}</span>
                        </td>
                        <td>{fmtUtc(r.created_at)}</td>
                        <td><Link to={`/inbox`} style={{ fontFamily:"monospace", fontSize:12, color:"var(--brand)" }}>{r.conversation_id?.slice(-8)}</Link></td>
                        <td>{r.is_synthetic && <Badge tone="amber">synthetic</Badge>}</td>
                      </tr>
                    ))}
                  </Table>}
                {(page > 0 || d.responses > 50) && (
                  <div className="mt-3 flex items-center gap-2 text-sm">
                    <Button size="sm" disabled={!page} onClick={() => setPage(page - 1)}>Previous</Button>
                    Page {page + 1}
                    <Button size="sm" disabled={d.items.length < 50} onClick={() => setPage(page + 1)}>Next</Button>
                  </div>
                )}
              </Card>
            </div>

            <Notice tone="blue">NPS, CES and post-appointment survey channels are planned but not yet built. This page shows post-resolution satisfaction surveys only.</Notice>
          </div>
        )}
      </QueryState>
    </>
  );
}

// ------------------------------------------------------------------ Outreach
const EVENT_TYPES = ["screening","vaccination","education","follow_up","other"] as const;
const EVENT_STATUSES = ["planned","active","completed","cancelled"] as const;
export function Outreach() {
  const qc = useQueryClient();
  const [status, setStatus] = useState("");
  const q = useQuery({ queryKey: ["outreach-events", status], queryFn: () => api(`/outreach/events?limit=50${status ? `&status=${status}` : ""}`) });
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({ name: "", description: "", event_type: "screening", location: "", region: "", start_date: today(), end_date: today(), organizer: "", max_participants: 100 });
  const [detail, setDetail] = useState<any | null>(null);
  const participants = useQuery({ queryKey: ["outreach-participants", detail?.id], queryFn: () => api(`/outreach/events/${detail.id}/participants`), enabled: !!detail });
  const create = useMutation({
    mutationFn: () => api("/outreach/events", { body: { ...form, max_participants: Number(form.max_participants) } }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["outreach-events"] }); setShowCreate(false); },
  });
  const [regContact, setRegContact] = useState("");
  const registerParticipant = useMutation({
    mutationFn: () => api(`/outreach/events/${detail.id}/participants`, { body: { contact_id: regContact, registered_via: "staff" } }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["outreach-participants"] }); setRegContact(""); },
  });
  return (
    <>
      <PageHeader title="Outreach"
        actions={<>
          <Select aria-label="Status" value={status} onChange={e => setStatus(e.target.value)}>
            <option value="">All statuses</option>
            {EVENT_STATUSES.map(s => <option key={s} value={s}>{s}</option>)}
          </Select>
          <Button variant="primary" onClick={() => setShowCreate(!showCreate)}>New event</Button>
        </>} />
      {showCreate && (
        <Card title="Create outreach event" className="mb-4">
          <form className="grid gap-3 sm:grid-cols-2" onSubmit={e => { e.preventDefault(); create.mutate(); }}>
            <Field label="Event name"><Input required value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} /></Field>
            <Field label="Type"><Select value={form.event_type} onChange={e => setForm({ ...form, event_type: e.target.value })}>
              {EVENT_TYPES.map(t => <option key={t} value={t}>{t}</option>)}
            </Select></Field>
            <Field label="Location"><Input value={form.location} onChange={e => setForm({ ...form, location: e.target.value })} /></Field>
            <Field label="Region"><Input value={form.region} onChange={e => setForm({ ...form, region: e.target.value })} /></Field>
            <Field label="Start date"><Input type="date" required value={form.start_date} onChange={e => setForm({ ...form, start_date: e.target.value })} /></Field>
            <Field label="End date"><Input type="date" required value={form.end_date} onChange={e => setForm({ ...form, end_date: e.target.value })} /></Field>
            <Field label="Organizer"><Input value={form.organizer} onChange={e => setForm({ ...form, organizer: e.target.value })} /></Field>
            <Field label="Max participants"><Input type="number" min={0} value={form.max_participants} onChange={e => setForm({ ...form, max_participants: Number(e.target.value) })} /></Field>
            <div className="sm:col-span-2"><Field label="Description"><Textarea rows={3} value={form.description} onChange={e => setForm({ ...form, description: e.target.value })} /></Field></div>
            <div className="flex items-center gap-3 sm:col-span-2">
              <Button type="submit" variant="primary" disabled={create.isPending}>Create</Button>
              <Button onClick={() => setShowCreate(false)}>Cancel</Button>
              <ErrorText error={create.error} />
            </div>
          </form>
        </Card>
      )}
      <div className="grid gap-4 xl:grid-cols-[1fr_400px]">
        <Card title="Events">
          <QueryState q={q} empty={!q.data?.items?.length}>
            <Table head={["Name", "Type", "Location", "Dates", "Status", "Participants", ""]}>
              {q.data?.items?.map((ev: any) => (
                <tr key={ev.id}>
                  <td><button className="font-medium text-blue-700 hover:underline dark:text-blue-300" onClick={() => setDetail(ev)}>{ev.name}</button></td>
                  <td>{ev.event_type}</td><td>{ev.location}</td>
                  <td>{ev.start_date} — {ev.end_date}</td>
                  <td><Badge>{ev.status}</Badge></td>
                  <td>{ev.participant_count ?? 0}</td>
                  <td><Button size="sm" onClick={() => setDetail(ev)}>View</Button></td>
                </tr>
              ))}
            </Table>
          </QueryState>
        </Card>
        {detail && (
          <div className="space-y-4">
            <Card title={detail.name} actions={<Button size="sm" onClick={() => setDetail(null)}>Close</Button>}>
              <dl className="grid grid-cols-2 gap-2 text-sm">
                <dt className="text-xs font-medium text-slate-500">Type</dt><dd>{detail.event_type}</dd>
                <dt className="text-xs font-medium text-slate-500">Location</dt><dd>{detail.location}</dd>
                <dt className="text-xs font-medium text-slate-500">Region</dt><dd>{detail.region || "—"}</dd>
                <dt className="text-xs font-medium text-slate-500">Dates</dt><dd>{detail.start_date} to {detail.end_date}</dd>
                <dt className="text-xs font-medium text-slate-500">Organizer</dt><dd>{detail.organizer || "—"}</dd>
                <dt className="text-xs font-medium text-slate-500">Status</dt><dd><Badge>{detail.status}</Badge></dd>
              </dl>
              {detail.description && <p className="mt-3 text-sm text-slate-600 dark:text-slate-300">{detail.description}</p>}
            </Card>
            <Card title="Participants">
              <form className="mb-3 flex gap-2" onSubmit={e => { e.preventDefault(); registerParticipant.mutate(); }}>
                <Input required placeholder="Contact ID" value={regContact} onChange={e => setRegContact(e.target.value)} />
                <Button type="submit" size="sm" variant="primary" disabled={registerParticipant.isPending}>Register</Button>
              </form>
              <ErrorText error={registerParticipant.error} />
              <QueryState q={participants} empty={!participants.data?.items?.length}>
                <Table head={["Contact", "Phone", "Status", "Via", "Referred", "Registered"]}>
                  {participants.data?.items?.map((p: any) => (
                    <tr key={p.id}>
                      <td>{p.contact_name || p.contact_id}</td><td>{p.contact_phone || "—"}</td><td><Badge>{p.status}</Badge></td>
                      <td>{p.registered_via}</td><td>{p.referred ? "Yes" : "No"}</td>
                      <td>{fmtUtc(p.registered_at)}</td>
                    </tr>
                  ))}
                </Table>
              </QueryState>
            </Card>
          </div>
        )}
      </div>
    </>
  );
}

// ------------------------------------------------------------------ Tickets
export function Tickets() {
  const { can } = useApp();
  const qc = useQueryClient();
  const [status, setStatus] = useState("");
  const [open, setOpen] = useState<any | null>(null);
  const [edit, setEdit] = useState({ status: "", resolution: "", comment: "" });
  const [fresh, setFresh] = useState({ kind: "complaint", priority: "normal", description: "" });
  const q = useQuery({ queryKey: ["tickets", status], queryFn: () => api(`/tickets?limit=200${status ? `&status=${status}` : ""}`) });
  const refresh = () => qc.invalidateQueries({ queryKey: ["tickets"] });
  const update = useMutation({
    mutationFn: (extra: object) => api(`/tickets/${open.id}`, { method: "PATCH", body: { status: edit.status || null, resolution: edit.resolution || null, comment: edit.comment || null, ...extra } }),
    onSuccess: (t) => { setOpen(t); setEdit({ status: "", resolution: t.resolution, comment: "" }); refresh(); },
  });
  const create = useMutation({ mutationFn: () => api("/tickets", { body: fresh }), onSuccess: () => { setFresh({ ...fresh, description: "" }); refresh(); } });
  const manage = can("tickets.manage");
  const canLeave = () => !open || (!(edit.status || edit.comment || edit.resolution!==open.resolution)) || window.confirm("Discard unsaved ticket changes?");
  const select = (t: any) => { if (update.isPending || !canLeave()) return;update.reset();setOpen(t); setEdit({ status: "", resolution: t.resolution, comment: "" }); };
  return (
    <>
      <PageHeader title="Tickets" />
      <div className="grid gap-4 xl:grid-cols-[1fr_420px]">
        <Card title="Tickets" actions={<Select aria-label="Status" value={status} onChange={(e) => setStatus(e.target.value)}><option value="">All</option>{["open", "in_progress", "resolved", "closed"].map((s) => <option key={s} value={s}>{s.replace("_", " ")}</option>)}</Select>}>
          <QueryState q={q} empty={!q.data?.items?.length}>
            <Table head={["Reference", "Type", "Description", "Priority", "Status", "Due", "Created"]}>
              {q.data?.items?.map((t: any) => (
                <tr key={t.id} className={open?.id === t.id ? "bg-navy-50 dark:bg-navy-800" : ""}>
                  <td><button className="font-mono text-xs text-navy-700 hover:underline dark:text-accent-500" onClick={() => select(t)}>{t.ref}</button></td>
                  <td>{t.kind}</td><td className="max-w-xs truncate">{t.description}</td><td><Badge>{t.priority}</Badge></td><td><Badge>{t.status}</Badge></td>
                  <td>{fmtUtc(t.due_at)} {t.overdue && <Badge tone="red">overdue</Badge>}</td><td>{fmtUtc(t.created_at)}</td>
                </tr>
              ))}
            </Table>
          </QueryState>
        </Card>
        <div className="space-y-4">
          {open && (
            <Card title={`${open.ref} — ${open.kind}`} actions={<Button size="sm" disabled={update.isPending} onClick={() => {if(canLeave())setOpen(null)}}>Close</Button>}>
              <p className="whitespace-pre-wrap text-sm">{open.description}</p>
              {open.is_synthetic && <div className="mt-2"><Badge tone="amber">synthetic</Badge></div>}
              <ol className="mt-3 space-y-1 border-l-2 border-slate-200 pl-3 text-xs text-slate-600 dark:border-navy-700 dark:text-slate-300">
                {open.history.map((h: any, i: number) => <li key={i}>{fmtUtc(h.at)} · {h.by}{h.status ? ` → ${h.status}` : ""}{h.assigned ? ` · assigned to ${h.assigned}` : ""}{h.comment ? ` · “${h.comment}”` : ""}</li>)}
              </ol>
              {manage && (
                <div className="mt-4 space-y-3">
                  <Field label="Change status"><Select value={edit.status} onChange={(e) => setEdit({ ...edit, status: e.target.value })}><option value="">Keep “{open.status.replace("_", " ")}”</option>{["open", "in_progress", "resolved", "closed"].map((s) => <option key={s} value={s}>{s.replace("_", " ")}</option>)}</Select></Field>
                  <Field label="Resolution (required to resolve or close)"><Textarea rows={3} value={edit.resolution} onChange={(e) => setEdit({ ...edit, resolution: e.target.value })} /></Field>
                  <Field label="Internal comment"><Input value={edit.comment} onChange={(e) => setEdit({ ...edit, comment: e.target.value })} /></Field>
                  <div className="flex gap-2"><Button variant="primary" disabled={update.isPending || (["resolved","closed"].includes(edit.status) && !edit.resolution?.trim())} onClick={() => update.mutate({})}>Save</Button><Button disabled={update.isPending || (["resolved","closed"].includes(edit.status) && !edit.resolution?.trim())} onClick={() => update.mutate({ assign_to_me: true })}>Assign to me</Button></div>
                  <ErrorText error={update.error} />
                </div>
              )}
            </Card>
          )}
          {manage && (
            <Card title="New ticket">
              <form className="space-y-3" onSubmit={(e) => { e.preventDefault(); create.mutate(); }}>
                <div className="grid grid-cols-2 gap-3">
                  <Field label="Type"><Select value={fresh.kind} onChange={(e) => setFresh({ ...fresh, kind: e.target.value })}><option value="complaint">Complaint</option><option value="enquiry">Enquiry</option></Select></Field>
                  <Field label="Priority"><Select value={fresh.priority} onChange={(e) => setFresh({ ...fresh, priority: e.target.value })}>{["low", "normal", "high", "urgent"].map((p) => <option key={p}>{p}</option>)}</Select></Field>
                </div>
                <Field label="Description"><Textarea rows={3} required minLength={5} value={fresh.description} onChange={(e) => setFresh({ ...fresh, description: e.target.value })} /></Field>
                <div className="flex items-center gap-3"><Button type="submit" variant="primary" disabled={create.isPending}>Create ticket</Button><ErrorText error={create.error} /></div>
              </form>
            </Card>
          )}
        </div>
      </div>
    </>
  );
}
