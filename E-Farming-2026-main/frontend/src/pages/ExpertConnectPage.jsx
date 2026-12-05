import {
  AlertCircle,
  Award,
  CheckCircle2,
  Image as ImageIcon,
  Info,
  Loader2,
  MapPin,
  MessageSquare,
  Send,
  ShieldCheck,
  UserCheck,
  UserPlus,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { StatusBadge } from "../components/StatusBadge";
import { listCrops } from "../services/cropService";
import {
  adminAssignConsultation,
  adminRegisterExpert,
  adminUpdateExpertApproval,
  applyAsExpert,
  browseExperts,
  fetchAdminExpertsOverview,
  fetchConsultationAttachmentBlob,
  fetchExpertIdentity,
  listAssignedConsultations,
  listMyConsultations,
  replyToConsultation,
  submitConsultation,
  updateConsultationStatus,
  updateMyAvailability,
} from "../services/expertService";
import { listFarms } from "../services/farmService";

const STATUS_TONES = {
  submitted: "neutral",
  pending_assignment: "warning",
  assigned: "neutral",
  in_progress: "warning",
  answered: "success",
  closed: "neutral",
};

const AVAIL_TONES = {
  available: "success",
  busy: "warning",
  unavailable: "error",
};

export function ExpertConnectPage() {
  const [tab, setTab] = useState("directory");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [successMsg, setSuccessMsg] = useState("");

  const [identity, setIdentity] = useState(null);
  const [directory, setDirectory] = useState({ items: [], specializations: [], empty_message: null });
  const [myConsultations, setMyConsultations] = useState([]);
  const [assignedConsultations, setAssignedConsultations] = useState([]);
  const [adminOverview, setAdminOverview] = useState({ experts: [], consultations: [] });
  const [farms, setFarms] = useState([]);
  const [crops, setCrops] = useState([]);

  // Directory filters
  const [specFilter, setSpecFilter] = useState("");
  const [availFilter, setAvailFilter] = useState("");
  const [searchText, setSearchText] = useState("");

  // Consultation request form
  const [consultForm, setConsultForm] = useState({
    expert_id: "",
    specialization: "Crop disease management",
    farm_id: "",
    crop_id: "",
    crop_name: "",
    title: "",
    problem_description: "",
    preferred_method: "online",
  });
  const [consultFile, setConsultFile] = useState(null);
  const [submittingConsult, setSubmittingConsult] = useState(false);

  // Reply drafts keyed by requestId
  const [replyDrafts, setReplyDrafts] = useState({});
  const [replyingId, setReplyingId] = useState("");

  // Expert apply form
  const [applyForm, setApplyForm] = useState({
    full_name: "",
    specialization: "Crop disease management",
    experience_years: "5",
    qualifications: "",
    location: "",
    consultation_method: "online",
    bio: "",
  });
  const [savingApply, setSavingApply] = useState(false);

  // Admin register form
  const [adminRegForm, setAdminRegForm] = useState({
    full_name: "",
    specialization: "Crop disease management",
    experience_years: "8",
    qualifications: "",
    location: "",
    consultation_method: "hybrid",
    bio: "",
  });
  const [assignTargets, setAssignTargets] = useState({});

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [idRes, dirRes, mineRes, farmsRes, cropsRes] = await Promise.all([
        fetchExpertIdentity(),
        browseExperts({
          specialization: specFilter || undefined,
          availability_status: availFilter || undefined,
          search: searchText.trim() || undefined,
        }),
        listMyConsultations(),
        listFarms(),
        listCrops(),
      ]);
      setIdentity(idRes);
      setDirectory(dirRes);
      setMyConsultations(mineRes.items || []);
      setFarms(farmsRes.items || []);
      setCrops(cropsRes.items || []);

      if (idRes?.is_approved_expert) {
        const assignedRes = await listAssignedConsultations();
        setAssignedConsultations(assignedRes.items || []);
      }
      if (idRes?.is_admin) {
        const adminRes = await fetchAdminExpertsOverview();
        setAdminOverview(adminRes);
      }
    } catch (err) {
      setError(err?.message || "Unable to load Expert Connect data.");
    } finally {
      setLoading(false);
    }
  }, [specFilter, availFilter, searchText]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleSelectExpert = (exp) => {
    setConsultForm((prev) => ({
      ...prev,
      expert_id: exp.id,
      specialization: exp.specialization,
      preferred_method: exp.consultation_method,
    }));
    setSuccessMsg(`Selected ${exp.full_name} for your consultation request below.`);
  };

  const handleSubmitConsult = async (e) => {
    e.preventDefault();
    setError("");
    setSuccessMsg("");
    if (consultForm.title.trim().length < 3 || consultForm.problem_description.trim().length < 5) {
      setError("Enter a clear subject (min 3 chars) and problem description (min 5 chars).");
      return;
    }

    const fd = new FormData();
    fd.append("specialization", consultForm.specialization);
    fd.append("title", consultForm.title.trim());
    fd.append("problem_description", consultForm.problem_description.trim());
    fd.append("preferred_method", consultForm.preferred_method);
    if (consultForm.expert_id) fd.append("expert_id", consultForm.expert_id);
    if (consultForm.farm_id) fd.append("farm_id", consultForm.farm_id);
    if (consultForm.crop_id) fd.append("crop_id", consultForm.crop_id);
    if (consultForm.crop_name.trim()) fd.append("crop_name", consultForm.crop_name.trim());
    if (consultFile) fd.append("file", consultFile);

    setSubmittingConsult(true);
    try {
      const created = await submitConsultation(fd);
      setConsultForm({
        expert_id: "",
        specialization: "Crop disease management",
        farm_id: "",
        crop_id: "",
        crop_name: "",
        title: "",
        problem_description: "",
        preferred_method: "online",
      });
      setConsultFile(null);
      setSuccessMsg(
        created.expert_id
          ? `Consultation submitted and assigned to ${created.expert_name || "expert"}.`
          : "Consultation submitted with status 'Pending Assignment'.",
      );
      setTab("my-requests");
      await loadAll();
    } catch (err) {
      setError(err?.message || "Failed to submit consultation request.");
    } finally {
      setSubmittingConsult(false);
    }
  };

  const handleViewAttachment = async (requestId) => {
    try {
      const blob = await fetchConsultationAttachmentBlob(requestId);
      const url = URL.createObjectURL(blob);
      window.open(url, "_blank", "noopener,noreferrer");
      setTimeout(() => URL.revokeObjectURL(url), 60000);
    } catch (err) {
      setError(err?.message || "Unable to load uploaded photo.");
    }
  };

  const handlePostReply = async (requestId, nextStatus) => {
    const draft = replyDrafts[requestId] || { message: "", recommendations: "" };
    if (!draft.message || draft.message.trim().length < 2) {
      setError("Enter a response message before submitting.");
      return;
    }
    setReplyingId(requestId);
    setError("");
    try {
      await replyToConsultation(requestId, {
        message: draft.message.trim(),
        recommendations: draft.recommendations?.trim() || null,
        next_status: nextStatus || undefined,
      });
      setReplyDrafts((prev) => ({ ...prev, [requestId]: { message: "", recommendations: "" } }));
      setSuccessMsg("Response recorded.");
      await loadAll();
    } catch (err) {
      setError(err?.message || "Unable to submit response.");
    } finally {
      setReplyingId("");
    }
  };

  const handleStatusChange = async (requestId, nextStatus) => {
    setError("");
    try {
      await updateConsultationStatus(requestId, nextStatus);
      setSuccessMsg(`Consultation status updated to '${nextStatus.replace("_", " ")}'.`);
      await loadAll();
    } catch (err) {
      setError(err?.message || "Unable to update consultation status.");
    }
  };

  const handleApplyExpert = async (e) => {
    e.preventDefault();
    setError("");
    setSuccessMsg("");
    setSavingApply(true);
    try {
      await applyAsExpert({
        ...applyForm,
        experience_years: Number(applyForm.experience_years || 0),
      });
      setSuccessMsg("Expert application submitted! It remains pending until verified & approved by an admin.");
      await loadAll();
    } catch (err) {
      setError(err?.message || "Unable to submit expert application.");
    } finally {
      setSavingApply(false);
    }
  };

  const handleAvailabilityChange = async (nextAvail) => {
    setError("");
    try {
      await updateMyAvailability({ availability_status: nextAvail });
      setSuccessMsg(`Availability updated to '${nextAvail}'.`);
      await loadAll();
    } catch (err) {
      setError(err?.message || "Failed to update availability.");
    }
  };

  const handleAdminRegister = async (e) => {
    e.preventDefault();
    setError("");
    try {
      await adminRegisterExpert({
        ...adminRegForm,
        experience_years: Number(adminRegForm.experience_years || 0),
        qualifications_verified: true,
        availability_status: "available",
      });
      setAdminRegForm({
        full_name: "",
        specialization: "Crop disease management",
        experience_years: "8",
        qualifications: "",
        location: "",
        consultation_method: "hybrid",
        bio: "",
      });
      setSuccessMsg("Verified agricultural expert registered.");
      await loadAll();
    } catch (err) {
      setError(err?.message || "Failed to register expert.");
    }
  };

  const handleAdminApproval = async (expertId, approvalStatus) => {
    setError("");
    try {
      await adminUpdateExpertApproval(expertId, {
        approval_status: approvalStatus,
        qualifications_verified: approvalStatus === "approved",
      });
      setSuccessMsg(`Expert status updated to '${approvalStatus}'.`);
      await loadAll();
    } catch (err) {
      setError(err?.message || "Failed to update expert approval.");
    }
  };

  const handleAdminAssign = async (requestId) => {
    const expId = assignTargets[requestId];
    if (!expId) {
      setError("Select an approved expert to assign.");
      return;
    }
    try {
      await adminAssignConsultation(requestId, expId);
      setSuccessMsg("Consultation assigned to expert.");
      await loadAll();
    } catch (err) {
      setError(err?.message || "Failed to assign consultation.");
    }
  };

  const approvedExpertsForAssign = adminOverview.experts.filter((e) => e.approval_status === "approved");

  return (
    <div className="space-y-6">
      {/* Top Tabs */}
      <section className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-border-subtle bg-white p-4 shadow-[var(--shadow-card)]">
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => setTab("directory")}
            className={`rounded-xl px-3.5 py-2 text-xs font-semibold ${
              tab === "directory" ? "bg-forest-900 text-white" : "bg-surface-canvas text-slate-700 hover:bg-surface-muted"
            }`}
          >
            Expert Directory &amp; Request
          </button>
          <button
            type="button"
            onClick={() => setTab("my-requests")}
            className={`rounded-xl px-3.5 py-2 text-xs font-semibold ${
              tab === "my-requests" ? "bg-forest-900 text-white" : "bg-surface-canvas text-slate-700 hover:bg-surface-muted"
            }`}
          >
            My Consultations ({myConsultations.length})
          </button>
          <button
            type="button"
            onClick={() => setTab("expert-workspace")}
            className={`rounded-xl px-3.5 py-2 text-xs font-semibold ${
              tab === "expert-workspace" ? "bg-forest-900 text-white" : "bg-surface-canvas text-slate-700 hover:bg-surface-muted"
            }`}
          >
            {identity?.is_approved_expert
              ? `Expert Workspace (${assignedConsultations.length})`
              : "Expert Registration"}
          </button>
          {identity?.is_admin && (
            <button
              type="button"
              onClick={() => setTab("admin")}
              className={`rounded-xl px-3.5 py-2 text-xs font-semibold ${
                tab === "admin" ? "bg-forest-900 text-white" : "bg-surface-canvas text-slate-700 hover:bg-surface-muted"
              }`}
            >
              Admin Management
            </button>
          )}
        </div>
        {identity && (
          <StatusBadge label={`Role: ${identity.account_role}`} tone="neutral" />
        )}
      </section>

      {successMsg && (
        <div className="flex items-center gap-2 rounded-xl border border-agri-200 bg-agri-50 px-4 py-3 text-xs font-medium text-forest-900">
          <CheckCircle2 className="h-4 w-4 shrink-0 text-agri-700" />
          <span>{successMsg}</span>
        </div>
      )}

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-800">
          <AlertCircle className="h-4 w-4 shrink-0 text-rose-600" />
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <div className="h-64 animate-pulse rounded-2xl bg-surface-muted" />
      ) : tab === "directory" ? (
        <div className="space-y-6">
          {/* Directory Filters */}
          <section className="grid gap-3 rounded-2xl border border-border-subtle bg-white p-4 shadow-[var(--shadow-card)] sm:grid-cols-3">
            <input
              type="text"
              value={searchText}
              onChange={(e) => setSearchText(e.target.value)}
              placeholder="Search verified experts by name, district..."
              className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs"
            />
            <select
              value={specFilter}
              onChange={(e) => setSpecFilter(e.target.value)}
              className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs font-medium"
            >
              <option value="">All Specializations</option>
              {(directory.specializations || []).map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
            <select
              value={availFilter}
              onChange={(e) => setAvailFilter(e.target.value)}
              className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs font-medium"
            >
              <option value="">All Availability</option>
              <option value="available">Available</option>
              <option value="busy">Busy</option>
              <option value="unavailable">Unavailable</option>
            </select>
          </section>

          {/* Verified Expert Directory */}
          <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
            <div className="mb-3 flex items-center gap-2">
              <UserCheck className="h-4 w-4 text-agri-700" />
              <h2 className="font-display text-base font-bold text-forest-950">
                Verified Agricultural Experts ({directory.items.length})
              </h2>
            </div>

            {directory.items.length === 0 ? (
              <div className="rounded-xl border border-amber-200 bg-amber-50 p-5 text-xs text-amber-950">
                <p className="font-bold">No Verified Experts Currently Available</p>
                <p className="mt-1">
                  {directory.empty_message} You can still submit a consultation request below — it will enter the{" "}
                  <strong>Pending Assignment</strong> queue until a verified specialist is assigned.
                </p>
              </div>
            ) : (
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {directory.items.map((exp) => (
                  <div
                    key={exp.id}
                    className="flex flex-col justify-between rounded-2xl border border-border-subtle bg-surface-canvas p-4 text-xs"
                  >
                    <div className="space-y-2">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <h3 className="font-display text-sm font-bold text-forest-950">{exp.full_name}</h3>
                          <p className="font-medium text-agri-700">{exp.specialization}</p>
                        </div>
                        <StatusBadge label={exp.availability_status} tone={AVAIL_TONES[exp.availability_status] || "neutral"} />
                      </div>
                      <p className="flex items-center gap-1.5 text-slate-600">
                        <MapPin className="h-3.5 w-3.5 text-slate-400" />
                        <span>{exp.location} &bull; {exp.experience_years} yrs exp.</span>
                      </p>
                      {exp.qualifications && (
                        <p className="flex items-center gap-1.5 text-slate-700">
                          {exp.qualifications_verified ? (
                            <ShieldCheck className="h-3.5 w-3.5 shrink-0 text-agri-700" />
                          ) : (
                            <Award className="h-3.5 w-3.5 shrink-0 text-slate-400" />
                          )}
                          <span>
                            {exp.qualifications}{" "}
                            {exp.qualifications_verified ? "(Verified)" : "(Unverified)"}
                          </span>
                        </p>
                      )}
                      <p className="text-[11px] text-slate-500">
                        Consultation mode: <strong className="uppercase">{exp.consultation_method.replace("_", " ")}</strong>
                      </p>
                      {exp.bio && <p className="text-slate-600 leading-relaxed">{exp.bio}</p>}
                    </div>

                    <button
                      type="button"
                      disabled={exp.availability_status === "unavailable"}
                      onClick={() => handleSelectExpert(exp)}
                      className="mt-4 inline-flex w-full items-center justify-center rounded-xl bg-forest-900 px-3 py-2 text-xs font-semibold text-white hover:bg-forest-800 disabled:opacity-50"
                    >
                      {exp.availability_status === "unavailable" ? "Currently Unavailable" : "Select for Consultation"}
                    </button>
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Request Consultation Form */}
          <section className="rounded-2xl border border-agri-200 bg-white p-6 shadow-[var(--shadow-card)]">
            <h2 className="mb-4 border-b border-border-subtle pb-3 font-display text-base font-bold text-forest-950">
              Submit Agricultural Consultation Request
            </h2>
            <form onSubmit={handleSubmitConsult} className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 text-xs">
              <div>
                <label className="block font-semibold text-slate-700">Specialization *</label>
                <select
                  value={consultForm.specialization}
                  onChange={(e) => setConsultForm((p) => ({ ...p, specialization: e.target.value }))}
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
                >
                  {(directory.specializations || []).map((s) => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block font-semibold text-slate-700">Preferred Expert (Optional)</label>
                <select
                  value={consultForm.expert_id}
                  onChange={(e) => setConsultForm((p) => ({ ...p, expert_id: e.target.value }))}
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
                >
                  <option value="">General Queue (Pending Assignment)</option>
                  {directory.items
                    .filter((e) => e.availability_status !== "unavailable")
                    .map((e) => (
                      <option key={e.id} value={e.id}>
                        {e.full_name} ({e.specialization})
                      </option>
                    ))}
                </select>
              </div>

              <div>
                <label className="block font-semibold text-slate-700">Consultation Mode *</label>
                <select
                  value={consultForm.preferred_method}
                  onChange={(e) => setConsultForm((p) => ({ ...p, preferred_method: e.target.value }))}
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
                >
                  <option value="online">Online Q&amp;A</option>
                  <option value="phone">Phone Call</option>
                  <option value="field_visit">Field Visit</option>
                  <option value="hybrid">Hybrid</option>
                </select>
              </div>

              <div>
                <label className="block font-semibold text-slate-700">Related Farm (Optional)</label>
                <select
                  value={consultForm.farm_id}
                  onChange={(e) => setConsultForm((p) => ({ ...p, farm_id: e.target.value }))}
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
                >
                  <option value="">None</option>
                  {farms.map((f) => (
                    <option key={f.id} value={f.id}>{f.name}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block font-semibold text-slate-700">Related Crop Cycle (Optional)</label>
                <select
                  value={consultForm.crop_id}
                  onChange={(e) => setConsultForm((p) => ({ ...p, crop_id: e.target.value }))}
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
                >
                  <option value="">None</option>
                  {crops.map((c) => (
                    <option key={c.id} value={c.id}>{c.crop_name}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block font-semibold text-slate-700">Attach Crop / Leaf Image (Optional)</label>
                <input
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  onChange={(e) => setConsultFile(e.target.files?.[0] || null)}
                  className="mt-1 w-full rounded-xl border border-border-subtle bg-surface-canvas px-3 py-1.5 text-xs"
                />
              </div>

              <div className="sm:col-span-2 lg:col-span-3">
                <label className="block font-semibold text-slate-700">Question Subject / Title *</label>
                <input
                  type="text"
                  value={consultForm.title}
                  onChange={(e) => setConsultForm((p) => ({ ...p, title: e.target.value }))}
                  placeholder="e.g., Yellowing leaves and brown spots on tomato plot"
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
                />
              </div>

              <div className="sm:col-span-2 lg:col-span-3">
                <label className="block font-semibold text-slate-700">Detailed Problem Description *</label>
                <textarea
                  rows={3}
                  value={consultForm.problem_description}
                  onChange={(e) => setConsultForm((p) => ({ ...p, problem_description: e.target.value }))}
                  placeholder="Describe crop stage, irrigation schedule, symptom duration, and recent sprays..."
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
                />
              </div>

              <div className="sm:col-span-2 lg:col-span-3 flex justify-end">
                <button
                  type="submit"
                  disabled={submittingConsult}
                  className="inline-flex items-center gap-2 rounded-xl bg-forest-900 px-5 py-2.5 text-xs font-semibold text-white hover:bg-forest-800 disabled:opacity-50"
                >
                  {submittingConsult ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
                  <span>Submit Consultation Request</span>
                </button>
              </div>
            </form>
          </section>
        </div>
      ) : tab === "my-requests" ? (
        <section className="space-y-4">
          {myConsultations.length === 0 ? (
            <div className="rounded-2xl border border-border-subtle bg-white p-10 text-center text-xs text-slate-500">
              You have not submitted any consultation requests yet.
            </div>
          ) : (
            myConsultations.map((req) => (
              <div key={req.id} className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)] text-xs space-y-3">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <h3 className="font-display text-sm font-bold text-forest-950">{req.title}</h3>
                    <p className="text-[11px] text-slate-500">
                      {req.specialization} &bull; Mode: {req.preferred_method}
                      {req.crop_name ? ` • Crop: ${req.crop_name}` : ""}
                      {req.expert_name ? ` • Assigned Expert: ${req.expert_name}` : " • Awaiting Assignment"}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <StatusBadge label={req.status.replace(/_/g, " ")} tone={STATUS_TONES[req.status] || "neutral"} />
                    {req.status !== "closed" && (
                      <button
                        type="button"
                        onClick={() => handleStatusChange(req.id, "closed")}
                        className="rounded-lg border border-border-subtle px-2.5 py-1 text-[11px] font-semibold text-slate-700 hover:bg-surface-muted"
                      >
                        Close Request
                      </button>
                    )}
                  </div>
                </div>

                <p className="rounded-xl bg-surface-canvas p-3 text-slate-700 leading-relaxed">{req.problem_description}</p>

                {req.has_attachment && (
                  <button
                    type="button"
                    onClick={() => handleViewAttachment(req.id)}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-agri-200 bg-agri-50 px-3 py-1.5 text-[11px] font-semibold text-forest-950"
                  >
                    <ImageIcon className="h-3.5 w-3.5" />
                    <span>View Uploaded Photo ({req.attachment_filename || "image"})</span>
                  </button>
                )}

                {req.responses?.length > 0 && (
                  <div className="space-y-2 border-t border-border-subtle pt-3">
                    <p className="flex items-center gap-1.5 font-bold text-forest-950">
                      <MessageSquare className="h-3.5 w-3.5 text-agri-700" />
                      Responses ({req.responses.length})
                    </p>
                    {req.responses.map((resp) => (
                      <div key={resp.id} className="rounded-xl border border-border-subtle bg-surface-canvas p-3">
                        <div className="flex items-center justify-between text-[11px]">
                          <span className="font-bold text-forest-950">
                            {resp.responder_name || resp.responder_role.toUpperCase()} ({resp.responder_role})
                          </span>
                          <span className="text-slate-400">{new Date(resp.created_at).toLocaleString("en-IN")}</span>
                        </div>
                        <p className="mt-1 text-slate-700">{resp.message}</p>
                        {resp.recommendations && (
                          <p className="mt-1.5 rounded-lg bg-agri-50 p-2 text-[11px] text-forest-950">
                            <strong>Recommendations:</strong> {resp.recommendations}
                          </p>
                        )}
                      </div>
                    ))}
                  </div>
                )}

                {req.status !== "closed" && (
                  <div className="flex gap-2 pt-1">
                    <input
                      type="text"
                      value={replyDrafts[req.id]?.message || ""}
                      onChange={(e) =>
                        setReplyDrafts((prev) => ({
                          ...prev,
                          [req.id]: { ...prev[req.id], message: e.target.value },
                        }))
                      }
                      placeholder="Add a follow-up note or field observation..."
                      className="flex-1 rounded-xl border border-border-subtle px-3 py-2 text-xs"
                    />
                    <button
                      type="button"
                      disabled={replyingId === req.id}
                      onClick={() => handlePostReply(req.id)}
                      className="rounded-xl bg-forest-900 px-3.5 py-2 text-xs font-semibold text-white"
                    >
                      Reply
                    </button>
                  </div>
                )}
              </div>
            ))
          )}
        </section>
      ) : tab === "expert-workspace" ? (
        <section className="space-y-6">
          {identity?.is_approved_expert ? (
            <>
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-agri-200 bg-white p-5 shadow-[var(--shadow-card)] text-xs">
                <div>
                  <h3 className="font-display text-sm font-bold text-forest-950">
                    Approved Expert: {identity.expert_profile.full_name}
                  </h3>
                  <p className="text-slate-600">{identity.expert_profile.specialization}</p>
                </div>
                <div className="flex items-center gap-2">
                  <span className="font-semibold text-slate-600">Availability:</span>
                  {["available", "busy", "unavailable"].map((av) => (
                    <button
                      key={av}
                      type="button"
                      onClick={() => handleAvailabilityChange(av)}
                      className={`rounded-lg px-3 py-1.5 font-semibold capitalize ${
                        identity.expert_profile.availability_status === av
                          ? "bg-forest-900 text-white"
                          : "bg-surface-canvas text-slate-700 hover:bg-surface-muted"
                      }`}
                    >
                      {av}
                    </button>
                  ))}
                </div>
              </div>

              {assignedConsultations.length === 0 ? (
                <div className="rounded-2xl border border-border-subtle bg-white p-8 text-center text-xs text-slate-500">
                  No consultation requests are currently assigned to you.
                </div>
              ) : (
                assignedConsultations.map((req) => (
                  <div key={req.id} className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)] text-xs space-y-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <h4 className="font-display text-sm font-bold text-forest-950">{req.title}</h4>
                        <p className="text-[11px] text-slate-500">
                          Farmer: {req.farmer_name || "Farmer"} &bull; {req.specialization}
                          {req.crop_name ? ` • Crop: ${req.crop_name}` : ""}
                        </p>
                      </div>
                      <StatusBadge label={req.status.replace(/_/g, " ")} tone={STATUS_TONES[req.status] || "neutral"} />
                    </div>
                    <p className="rounded-xl bg-surface-canvas p-3 text-slate-700">{req.problem_description}</p>
                    {req.has_attachment && (
                      <button
                        type="button"
                        onClick={() => handleViewAttachment(req.id)}
                        className="inline-flex items-center gap-1.5 rounded-lg border border-agri-200 bg-agri-50 px-3 py-1.5 text-[11px] font-semibold text-forest-950"
                      >
                        <ImageIcon className="h-3.5 w-3.5" />
                        <span>Inspect Farmer Attachment</span>
                      </button>
                    )}

                    <div className="space-y-2 border-t border-border-subtle pt-3">
                      <textarea
                        rows={2}
                        value={replyDrafts[req.id]?.message || ""}
                        onChange={(e) =>
                          setReplyDrafts((prev) => ({
                            ...prev,
                            [req.id]: { ...prev[req.id], message: e.target.value },
                          }))
                        }
                        placeholder="Write agronomic assessment & response..."
                        className="w-full rounded-xl border border-border-subtle px-3 py-2 text-xs"
                      />
                      <input
                        type="text"
                        value={replyDrafts[req.id]?.recommendations || ""}
                        onChange={(e) =>
                          setReplyDrafts((prev) => ({
                            ...prev,
                            [req.id]: { ...prev[req.id], recommendations: e.target.value },
                          }))
                        }
                        placeholder="Optional practical recommendations / follow-up steps..."
                        className="w-full rounded-xl border border-border-subtle px-3 py-2 text-xs"
                      />
                      <div className="flex flex-wrap justify-end gap-2">
                        <button
                          type="button"
                          onClick={() => handleStatusChange(req.id, "in_progress")}
                          className="rounded-xl border border-border-subtle px-3 py-1.5 font-semibold"
                        >
                          Mark In Progress
                        </button>
                        <button
                          type="button"
                          disabled={replyingId === req.id}
                          onClick={() => handlePostReply(req.id, "answered")}
                          className="rounded-xl bg-forest-900 px-4 py-1.5 font-semibold text-white"
                        >
                          Send Answer &amp; Mark Answered
                        </button>
                      </div>
                    </div>
                  </div>
                ))
              )}
            </>
          ) : identity?.expert_profile ? (
            <div className="rounded-2xl border border-amber-200 bg-amber-50 p-6 text-xs text-amber-950">
              <p className="font-bold">Expert Profile Status: {identity.expert_profile.approval_status.toUpperCase()}</p>
              <p className="mt-1">
                Your application ({identity.expert_profile.specialization}, {identity.expert_profile.location}) is awaiting admin verification before appearing in the public directory.
              </p>
            </div>
          ) : (
            <div className="rounded-2xl border border-border-subtle bg-white p-6 shadow-[var(--shadow-card)]">
              <div className="mb-4 flex items-center gap-2 border-b border-border-subtle pb-3">
                <UserPlus className="h-4 w-4 text-agri-700" />
                <h2 className="font-display text-base font-bold text-forest-950">
                  Apply to Join as a Verified Agricultural Expert
                </h2>
              </div>
              <form onSubmit={handleApplyExpert} className="grid gap-4 sm:grid-cols-2 text-xs">
                <div>
                  <label className="block font-semibold text-slate-700">Full Name *</label>
                  <input
                    type="text"
                    required
                    value={applyForm.full_name}
                    onChange={(e) => setApplyForm((p) => ({ ...p, full_name: e.target.value }))}
                    className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block font-semibold text-slate-700">Specialization *</label>
                  <select
                    value={applyForm.specialization}
                    onChange={(e) => setApplyForm((p) => ({ ...p, specialization: e.target.value }))}
                    className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
                  >
                    {(directory.specializations || []).map((s) => (
                      <option key={s} value={s}>{s}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block font-semibold text-slate-700">Years of Experience *</label>
                  <input
                    type="number"
                    min="0"
                    value={applyForm.experience_years}
                    onChange={(e) => setApplyForm((p) => ({ ...p, experience_years: e.target.value }))}
                    className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block font-semibold text-slate-700">Location (District / KVK) *</label>
                  <input
                    type="text"
                    required
                    value={applyForm.location}
                    onChange={(e) => setApplyForm((p) => ({ ...p, location: e.target.value }))}
                    className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block font-semibold text-slate-700">Qualifications</label>
                  <input
                    type="text"
                    value={applyForm.qualifications}
                    onChange={(e) => setApplyForm((p) => ({ ...p, qualifications: e.target.value }))}
                    placeholder="e.g., M.Sc. Plant Pathology, UAS Bangalore"
                    className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block font-semibold text-slate-700">Consultation Mode</label>
                  <select
                    value={applyForm.consultation_method}
                    onChange={(e) => setApplyForm((p) => ({ ...p, consultation_method: e.target.value }))}
                    className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
                  >
                    <option value="online">Online</option>
                    <option value="phone">Phone</option>
                    <option value="field_visit">Field Visit</option>
                    <option value="hybrid">Hybrid</option>
                  </select>
                </div>
                <div className="sm:col-span-2">
                  <label className="block font-semibold text-slate-700">Profile Description</label>
                  <textarea
                    rows={3}
                    value={applyForm.bio}
                    onChange={(e) => setApplyForm((p) => ({ ...p, bio: e.target.value }))}
                    className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
                  />
                </div>
                <div className="sm:col-span-2 flex justify-end">
                  <button
                    type="submit"
                    disabled={savingApply}
                    className="rounded-xl bg-forest-900 px-5 py-2.5 text-xs font-semibold text-white"
                  >
                    {savingApply ? "Submitting..." : "Submit Application for Verification"}
                  </button>
                </div>
              </form>
            </div>
          )}
        </section>
      ) : tab === "admin" && identity?.is_admin ? (
        <section className="space-y-6">
          <div className="rounded-2xl border border-border-subtle bg-white p-6 shadow-[var(--shadow-card)]">
            <h3 className="mb-3 font-display text-base font-bold text-forest-950">
              Admin: Register Verified Expert
            </h3>
            <form onSubmit={handleAdminRegister} className="grid gap-3 sm:grid-cols-3 text-xs">
              <input
                type="text"
                required
                placeholder="Full Name *"
                value={adminRegForm.full_name}
                onChange={(e) => setAdminRegForm((p) => ({ ...p, full_name: e.target.value }))}
                className="rounded-xl border px-3 py-2"
              />
              <select
                value={adminRegForm.specialization}
                onChange={(e) => setAdminRegForm((p) => ({ ...p, specialization: e.target.value }))}
                className="rounded-xl border px-3 py-2"
              >
                {(directory.specializations || []).map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </select>
              <input
                type="text"
                required
                placeholder="Location *"
                value={adminRegForm.location}
                onChange={(e) => setAdminRegForm((p) => ({ ...p, location: e.target.value }))}
                className="rounded-xl border px-3 py-2"
              />
              <input
                type="text"
                placeholder="Verified Qualifications"
                value={adminRegForm.qualifications}
                onChange={(e) => setAdminRegForm((p) => ({ ...p, qualifications: e.target.value }))}
                className="rounded-xl border px-3 py-2"
              />
              <input
                type="number"
                placeholder="Experience Years"
                value={adminRegForm.experience_years}
                onChange={(e) => setAdminRegForm((p) => ({ ...p, experience_years: e.target.value }))}
                className="rounded-xl border px-3 py-2"
              />
              <button type="submit" className="rounded-xl bg-forest-900 px-4 py-2 font-semibold text-white">
                Register &amp; Approve
              </button>
            </form>
          </div>

          <div className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)] text-xs">
            <h3 className="mb-3 font-display text-sm font-bold text-forest-950">
              Expert Applications &amp; Approvals ({adminOverview.experts.length})
            </h3>
            <div className="space-y-2">
              {adminOverview.experts.map((exp) => (
                <div key={exp.id} className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-surface-canvas p-3">
                  <div>
                    <span className="font-bold text-forest-950">{exp.full_name}</span> &bull; {exp.specialization} ({exp.location})
                    <p className="text-[11px] text-slate-500">{exp.qualifications || "No qualifications listed"}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <StatusBadge label={exp.approval_status} tone={exp.approval_status === "approved" ? "success" : "warning"} />
                    {exp.approval_status !== "approved" && (
                      <button
                        type="button"
                        onClick={() => handleAdminApproval(exp.id, "approved")}
                        className="rounded-lg bg-agri-600 px-2.5 py-1 font-semibold text-white"
                      >
                        Approve
                      </button>
                    )}
                    {exp.approval_status !== "rejected" && (
                      <button
                        type="button"
                        onClick={() => handleAdminApproval(exp.id, "rejected")}
                        className="rounded-lg bg-rose-600 px-2.5 py-1 font-semibold text-white"
                      >
                        Reject
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)] text-xs">
            <h3 className="mb-3 font-display text-sm font-bold text-forest-950">
              Consultation Assignment Queue ({adminOverview.consultations.length})
            </h3>
            <div className="space-y-2">
              {adminOverview.consultations.map((req) => (
                <div key={req.id} className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-surface-canvas p-3">
                  <div>
                    <span className="font-bold text-forest-950">{req.title}</span> &bull; {req.specialization}
                    <p className="text-[11px] text-slate-500">
                      Status: {req.status} &bull; Expert: {req.expert_name || "Unassigned"}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <select
                      value={assignTargets[req.id] || ""}
                      onChange={(e) => setAssignTargets((p) => ({ ...p, [req.id]: e.target.value }))}
                      className="rounded-lg border px-2 py-1 text-xs"
                    >
                      <option value="">Assign expert...</option>
                      {approvedExpertsForAssign.map((e) => (
                        <option key={e.id} value={e.id}>{e.full_name}</option>
                      ))}
                    </select>
                    <button
                      type="button"
                      onClick={() => handleAdminAssign(req.id)}
                      className="rounded-lg bg-forest-900 px-3 py-1 font-semibold text-white"
                    >
                      Assign
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </section>
      ) : null}
    </div>
  );
}
